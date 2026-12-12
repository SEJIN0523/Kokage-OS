"""Kokage Files. Optional read-only local browser, never takes over the desktop."""
import os
from pathlib import Path
import sys
from preview import Q, G, W, HOME, SHARE, azure, color_set, preferences, style, label

Qt=Q.Qt
Model = getattr(G,'QFileSystemModel',None) or W.QFileSystemModel
extensions={'.png','.jpg','.jpeg','.webp','.bmp'}


class Ready(Q.QObject):
    loaded=Q.pyqtSignal(str,int,G.QImage)


class Decode(Q.QRunnable):
    def __init__(self,path,width,signal):
        super().__init__()
        self.path,self.width,self.signal=path,width,signal
    def run(self):
        reader=G.QImageReader(self.path)
        suffix=Path(self.path).suffix[1:].lower()
        reader.setFormat(('jpeg' if suffix=='jpg' else suffix).encode('ascii'))
        reader.setAutoDetectImageFormat(False)
        reader.setAutoTransform(True)
        size=reader.size()
        image=G.QImage()
        if size.isValid() and 0<size.width()*size.height()<=40000000:
            reader.setScaledSize(size.scaled(self.width,self.width,Qt.AspectRatioMode.KeepAspectRatio))
            image=reader.read()
        try:
            self.signal.loaded.emit(self.path,self.width,image)
        except RuntimeError:
            pass


class LocalModel(Model):
    def __init__(self,parent):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setFilter(Q.QDir.Filter.AllEntries | Q.QDir.Filter.NoDotAndDotDot)
        self.signal=Ready(self)
        self.signal.loaded.connect(self.decoded)
        self.pool=Q.QThreadPool(self)
        self.pool.setMaxThreadCount(2)
        self.pending=set()
        self.folder=G.QIcon()

    def thumb(self,path,width):
        p=Path(path)
        if p.suffix.lower() not in extensions or p.is_symlink():
            return None
        info=self.fileInfo(self.index(path))
        if not info.isFile() or info.size()>32*1024*1024:
            return None
        key=f'kokage:{info.lastModified().toMSecsSinceEpoch()}:{info.size()}:{width}:{path}'
        pix=G.QPixmapCache.find(key)
        if pix is not None and not pix.isNull():
            return pix
        if (path,width) not in self.pending and len(self.pending)<48:
            self.pending.add((path,width))
            self.pool.start(Decode(path,width,self.signal))
        return None

    def decoded(self,path,width,image):
        self.pending.discard((path,width))
        idx=self.index(path)
        if not idx.isValid():
            return
        info=self.fileInfo(idx)
        key=f'kokage:{info.lastModified().toMSecsSinceEpoch()}:{info.size()}:{width}:{path}'
        if not image.isNull():
            G.QPixmapCache.insert(key,G.QPixmap.fromImage(image))
            self.dataChanged.emit(idx,idx,[int(Qt.ItemDataRole.DecorationRole)])
    def data(self,index,role=Qt.ItemDataRole.DisplayRole):
        if role==Qt.ItemDataRole.DecorationRole and index.column()==0 and index.isValid():
            if self.isDir(index) and not self.folder.isNull():
                return self.folder
            pix=self.thumb(self.filePath(index),288)
            if pix is not None:
                return G.QIcon(pix)
        return super().data(index,role)


# Draw the same small glyphs even when no system icon theme is installed.
def glyph(name,ink):
    pm=G.QPixmap(48,48)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.GlobalColor.transparent)
    p=G.QPainter(pm)
    p.setRenderHint(G.QPainter.RenderHint.Antialiasing)
    p.setPen(G.QPen(G.QColor(ink),1.7,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
    def box(x,y,w,h,r=2):
        p.drawRoundedRect(Q.QRectF(x,y,w,h),r,r)
    def line(*points):
        for a,b in zip(points,points[1:]):
            p.drawLine(Q.QPointF(*a),Q.QPointF(*b))
    if name=='user-home':
        line((3,10),(12,3),(21,10),(21,20),(15,20),(15,14),(9,14),(9,20),(3,20),(3,10))
    elif name=='user-desktop':
        box(2,4,20,13);line((12,17),(12,21));line((8,21),(16,21))
    elif name=='folder-download':
        line((12,3),(12,15));line((7,10),(12,15),(17,10));line((4,16),(4,20),(20,20),(20,16))
    elif name=='folder-documents':
        line((5,3),(14,3),(19,8),(19,21),(5,21),(5,3));line((14,3),(14,8),(19,8))
        for y in [12,16]:line((9,y),(15,y))
    elif name=='folder-pictures':
        box(3,4,18,16);p.drawEllipse(7,8,2,2);line((4,18),(9,13),(12,16),(17,11),(21,15))
    elif name=='folder-music':
        line((9,17),(9,6),(20,3),(20,15));p.drawEllipse(3,15,6,5);p.drawEllipse(14,13,6,5)
    elif name=='go-previous':line((15,5),(8,12),(15,19))
    elif name=='go-up':line((5,12),(12,5),(19,12));line((12,5),(12,20))
    elif name=='tab-new':line((5,12),(19,12));line((12,5),(12,19))
    elif name=='search':p.drawEllipse(4,4,13,13);line((15,15),(21,21))
    elif name=='document-preview':box(2,4,20,16);line((15,4),(15,20))
    elif name=='view-list-details':
        for y in [6,12,18]:line((4,y),(5,y));line((9,y),(20,y))
    elif name=='grid':
        for x in (3,14):
            for y in (3,14):box(x,y,7,7,1.4)
    elif name=='folder':
        line((3,6),(3,19),(21,19),(21,8),(12,8),(9,5),(3,5),(3,6));line((3,10),(21,10))
    elif name=='open':line((5,19),(18,6));line((7,6),(18,6),(18,17))
    p.end()
    return G.QIcon(pm)


class Gallery(W.QStyledItemDelegate):
    def sizeHint(self,option,index):
        return self.parent().gridSize()

    def paint(self,p,o,index):
        c=self.parent().window().colors
        selected=o.state & W.QStyle.StateFlag.State_Selected
        hover=o.state & W.QStyle.StateFlag.State_MouseOver
        p.save()
        p.setRenderHint(G.QPainter.RenderHint.Antialiasing)
        p.setRenderHint(G.QPainter.RenderHint.SmoothPixmapTransform)
        r=Q.QRectF(o.rect).adjusted(6,4,-6,-4)
        if selected or hover:
            p.setPen(G.QPen(G.QColor(c['focus']),1) if selected else Qt.PenStyle.NoPen)
            p.setBrush(G.QColor(c['selection' if selected else 'rowHover']))
            p.drawRoundedRect(r,12,12)
        m=index.model()
        model=m.sourceModel()
        src=m.mapToSource(index)
        folder=model.isDir(src)
        pic=None if folder else model.thumb(model.filePath(src),288)
        w=min(188,r.width()-20)
        target=Q.QRectF(r.center().x()-w/2,r.top()+12,w,112)
        if pic:
            crop=Q.QSizeF(pic.size())
            crop.scale(target.size(),Qt.AspectRatioMode.KeepAspectRatioByExpanding)
            dest=Q.QRectF(Q.QPointF(),crop)
            dest.moveCenter(target.center())
            clip=G.QPainterPath()
            clip.addRoundedRect(target,9,9)
            p.save()
            p.setClipPath(clip)
            p.drawPixmap(dest,pic,Q.QRectF(pic.rect()))
            p.restore()
        else:
            icon=index.data(Qt.ItemDataRole.DecorationRole)
            if icon:
                size=110 if folder else 72
                icon.paint(p,Q.QRectF(target.center().x()-size/2,target.center().y()-size/2,size,size).toRect())
        p.setPen(G.QColor(c['text']))
        name=o.fontMetrics.elidedText(index.data(),Qt.TextElideMode.ElideMiddle,int(r.width()-14))
        p.drawText(Q.QRectF(r.x(),target.bottom()+7,r.width(),28),int(Qt.AlignmentFlag.AlignCenter),name)
        p.restore()


class Grid(W.QListView):
    def resizeEvent(self,event):
        super().resizeEvent(event)
        width=self.viewport().width()
        cell=Q.QSize(max(120,(width-2)//max(1,width//192)),174)
        if cell!=self.gridSize():
            self.setGridSize(cell)


class Names(Q.QSortFilterProxyModel):
    def lessThan(self,left,right):
        model=self.sourceModel()
        if model.isDir(left)!=model.isDir(right):
            return model.isDir(left) == (self.sortOrder()==Qt.SortOrder.AscendingOrder)
        return super().lessThan(left,right)

    def filterAcceptsRow(self,row,parent):
        # Ancestors of the visible folder must remain in the proxy.
        if self.sourceModel().filePath(parent)!=str(getattr(self.parent(),'path','')):
            return True
        return super().filterAcceptsRow(row,parent)


class Tab(W.QWidget):
    def __init__(self,win,path):
        super().__init__()
        self.win=win
        self.history=[]
        self.proxy=Names(self)
        self.proxy.setSourceModel(win.model)
        self.proxy.setFilterKeyColumn(0)
        self.proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.stack=W.QStackedLayout(self)
        self.grid=Grid()
        self.grid.setItemDelegate(Gallery(self.grid))
        self.grid.setMouseTracking(True)
        self.grid.setVerticalScrollMode(W.QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.grid.setViewMode(W.QListView.ViewMode.IconMode)
        self.grid.setMovement(W.QListView.Movement.Static)
        self.grid.setResizeMode(W.QListView.ResizeMode.Adjust)
        self.grid.setGridSize(Q.QSize(198,164))
        self.grid.setIconSize(Q.QSize(154,106))
        self.grid.setWordWrap(False)
        self.table=W.QTreeView()
        self.table.setRootIsDecorated(False)
        self.table.setItemsExpandable(False)
        self.table.setSortingEnabled(True)
        self.table.setIconSize(Q.QSize(26,26))
        self.table.setUniformRowHeights(True)
        self.table.setIconSize(Q.QSize(20,20))
        self.filter=''
        for v in (self.grid,self.table):
            self.stack.addWidget(v)
            v.setModel(self.proxy)
            v.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
            v.setDragDropMode(W.QAbstractItemView.DragDropMode.NoDragDrop)
            v.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection)
            v.activated.connect(self.open)
        self.table.sortByColumn(0,Qt.SortOrder.AscendingOrder)
        self.table.setColumnWidth(0,245)
        self.table.header().setMinimumSectionSize(90)
        self.table.setSelectionModel(self.grid.selectionModel())
        self.grid.selectionModel().currentChanged.connect(lambda *_:win.preview())
        for event in (self.proxy.rowsInserted,self.proxy.rowsRemoved,self.proxy.modelReset):
            event.connect(win.count_items)
        self.visit(path)

    def visit(self,path,remember=True):
        path=Path(os.path.abspath(path))
        if not path.is_dir() or not os.access(path,os.R_OK|os.X_OK):
            self.win.message.setText('열 수 없는 폴더입니다.')
            return
        if remember and hasattr(self,'path') and self.path!=path:
            self.history.append(self.path)
            self.history=self.history[-128:]
        self.path=path
        self.filter=''
        self.proxy.setFilterFixedString('')
        i=self.proxy.mapFromSource(self.win.model.setRootPath(str(path)))
        self.grid.selectionModel().clear()
        for view in (self.grid,self.table):
            view.setRootIndex(i)
        if self.win.tabs.currentWidget()==self:
            self.win.sync()

    def selected(self):
        idx=self.grid.currentIndex()
        if idx.isValid():
            path=Path(self.win.model.filePath(self.proxy.mapToSource(idx)))
            if path.parent==self.path:
                return path

    def open(self,index):
        path=Path(self.win.model.filePath(self.proxy.mapToSource(index)))
        if path.is_dir():
            self.visit(path)
        elif path.is_file() and path.suffix.lower() in extensions and not path.is_symlink():
            self.win.details.setChecked(True)
            self.win.preview()
        else:
            self.win.message.setText('파일 열기와 변경은 기존 탐색기에서 진행하세요.')


class Browser(W.QWidget):
    def __init__(self,path=HOME):
        super().__init__()
        self.setWindowTitle('Kokage Files · 미리보기')
        self.resize(1148,650)
        self.model=LocalModel(self)
        self.tabs=W.QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setTabBarAutoHide(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.sync)
        self.model.signal.loaded.connect(self.loaded)
        outer=W.QHBoxLayout(self)
        outer.setContentsMargins(0,0,0,0)
        outer.setSpacing(0)
        side=W.QFrame()
        side.setObjectName('sidebar')
        side.setFixedWidth(204)
        nav=W.QVBoxLayout(side)
        nav.setContentsMargins(17,24,17,18)
        nav.setSpacing(10)
        self.brand=label('')
        brand=W.QHBoxLayout()
        brand.setContentsMargins(10,0,0,0)
        brand.setSpacing(10)
        brand.addWidget(self.brand)
        brand.addWidget(label('파일','title'),1)
        nav.addLayout(brand)
        nav.addSpacing(20)
        nav.addWidget(label('   즐겨찾기','muted'))
        self.places=W.QListWidget()
        self.places.setIconSize(Q.QSize(20,20))
        self.places.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.places.setFrameShape(W.QFrame.Shape.NoFrame)
        for name,key,icon in [('홈','HomeLocation','user-home'),('바탕 화면','DesktopLocation','user-desktop'),
                              ('다운로드','DownloadLocation','folder-download'),('문서','DocumentsLocation','folder-documents'),
                              ('사진','PicturesLocation','folder-pictures'),('음악','MusicLocation','folder-music')]:
            d=Q.QStandardPaths.writableLocation(getattr(Q.QStandardPaths.StandardLocation,key))
            if d and Path(d).is_dir():
                item=W.QListWidgetItem('  '+name)
                item.setData(257,icon)
                item.setData(Qt.ItemDataRole.UserRole,d)
                item.setSizeHint(Q.QSize(140,42))
                self.places.addItem(item)
        self.places.itemActivated.connect(lambda i:self.tab().visit(i.data(Qt.ItemDataRole.UserRole)))
        self.places.itemClicked.connect(lambda i:self.tab().visit(i.data(Qt.ItemDataRole.UserRole)))
        nav.addWidget(self.places)
        self.space=label('','muted')
        self.meter=W.QProgressBar()
        self.meter.setTextVisible(False)
        self.meter.setFixedHeight(4)
        nav.addWidget(self.space)
        nav.addWidget(self.meter)
        nav.addSpacing(10)
        stock=self.stock_button=W.QPushButton('  파일 관리자 열기')
        stock.clicked.connect(self.stock)
        nav.addWidget(stock)
        outer.addWidget(side)
        right=W.QVBoxLayout()
        right.setContentsMargins(22,19,22,15)
        right.setSpacing(14)
        outer.addLayout(right,1)
        bar=W.QHBoxLayout()
        bar.setSpacing(5)
        self.buttons={}
        right.addLayout(bar)
        def btn(name,key,fn,check=False):
            b=W.QToolButton()
            b.setText(name)
            b.setToolTip(name)
            b.setAccessibleName(name)
            b.setCheckable(check)
            self.buttons[key]=b
            b.setAutoRaise(True)
            b.setIconSize(Q.QSize(19,19))
            b.setFixedSize(36,36)
            b.clicked.connect(fn)
            bar.addWidget(b)
            return b
        self.back=btn('뒤로','go-previous',self.go_back)
        btn('위로','go-up',lambda:self.tab().visit(self.tab().path.parent))
        self.location=W.QLineEdit()
        self.location.setAccessibleName('폴더 경로')
        self.location.returnPressed.connect(lambda:self.tab().visit(os.path.expanduser(self.location.text())))
        self.crumbs=W.QWidget()
        self.trail=W.QHBoxLayout(self.crumbs)
        self.trail.setContentsMargins(0,0,0,0)
        self.trail.setSpacing(1)
        self.trail.setSizeConstraint(W.QLayout.SizeConstraint.SetNoConstraint)
        self.address=W.QStackedWidget()
        self.address.addWidget(self.crumbs)
        self.address.addWidget(self.location)
        self.location.editingFinished.connect(lambda:self.address.setCurrentIndex(0))
        self.crumbs.mouseDoubleClickEvent=lambda _:self.edit_path()
        self.crumbs.setToolTip('경로 편집  Ctrl+L')
        bar.addWidget(self.address,1)
        self.search=W.QLineEdit()
        self.search.setAccessibleName('이름 검색')
        self.search.setPlaceholderText('파일 검색')
        self.search.setMaximumWidth(182)
        self.search.setMinimumWidth(86)
        self.search_icon=self.search.addAction(G.QIcon(),W.QLineEdit.ActionPosition.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.query)
        bar.addWidget(self.search)
        btn('새 탭','tab-new',self.add)
        self.tiles=btn('아이콘','grid',lambda:self.view(False),True)
        self.listed=btn('목록','view-list-details',self.view,True)
        self.details=btn('미리보기','document-preview',self.preview,True)
        rule=W.QFrame()
        rule.setFixedHeight(1)
        rule.setObjectName('rule')
        right.addWidget(rule)
        heading=W.QHBoxLayout()
        heading.setContentsMargins(9,2,10,0)
        self.heading=label('','title')
        self.heading.setMinimumWidth(0)
        self.heading.setSizePolicy(W.QSizePolicy.Policy.Ignored,W.QSizePolicy.Policy.Preferred)
        heading.addWidget(self.heading,1)
        self.count=label('','muted')
        heading.addWidget(self.count)
        right.addLayout(heading)
        split=W.QSplitter()
        split.setHandleWidth(1)
        split.setChildrenCollapsible(False)
        split.addWidget(self.tabs)
        self.info=W.QFrame()
        details=W.QVBoxLayout(self.info)
        self.picture=label('')
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.caption=label('')
        self.caption.setWordWrap(True)
        self.info.setMaximumWidth(280)
        details.addWidget(self.picture)
        details.addWidget(self.caption)
        details.addStretch()
        split.addWidget(self.info)
        split.setSizes([650,272])
        right.addWidget(split,1)
        self.message=label('','muted')
        right.addWidget(self.message)
        self.reload()
        self.add(path if path.is_dir() and os.access(path,os.R_OK|os.X_OK) else HOME)
        self.watch=Q.QFileSystemWatcher(self)
        config=HOME/'.config/kokage'
        if config.exists():
            self.watch.addPath(str(config))
        self.watch.directoryChanged.connect(self.reload)
        shortcut=getattr(G,'QShortcut',None) or W.QShortcut
        for key,slot in [('Ctrl+T',self.add),('Ctrl+W',lambda:self.close_tab(self.tabs.currentIndex())),
                         ('Ctrl+L',self.edit_path),('Escape',lambda:self.address.setCurrentIndex(0)),('Ctrl+F',self.search.setFocus),('Alt+Left',self.go_back),
                         ('Ctrl+I',self.details.click),('Alt+Up',lambda:self.tab().visit(self.tab().path.parent))]:
            shortcut(G.QKeySequence(key),self).activated.connect(slot)

    def reload(self,*args):
        state=preferences()
        f=state.get('theme','lumen')
        mode=state.get('variant','light')
        if f not in azure.FAMILIES:
            f='lumen'
        if mode not in ('light','dark'):
            mode='light'
        c=self.colors=color_set(f,mode)
        style(self,f,mode,"""
        #sidebar {border-right:1px solid %(line)s}
        #sidebar QListWidget::item {padding-left:10px;border-radius:8px;margin:1px 0}
        #sidebar QListWidget::item:selected {background:%(selection)s;font-weight:600}
        QToolButton,QPushButton {border:1px solid transparent;padding:4px;border-radius:8px}
        QToolButton:checked {background:%(selection)s;border-color:transparent}
        QToolButton:focus,QPushButton:focus,QLineEdit:focus {border:1px solid %(focus)s}
        QLineEdit {padding:6px 9px;border:1px solid transparent;background:%(window)s;border-radius:10px}
        QScrollBar:vertical {border:none;background:transparent;width:8px;margin:0px}
        QScrollBar::handle:vertical {background:%(border)s;border-radius:4px;min-height:24px}
        QScrollBar::sub-line:vertical,QScrollBar::add-line:vertical {height:0px}
        QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {background:transparent}
        #rule {background:%(line)s}
        #sidebar QProgressBar {border:none;background:%(border)s;border-radius:2px}
        #sidebar QProgressBar::chunk {background:%(accent)s;border-radius:2px}
        #sidebar QPushButton {background:%(surface)s;border:1px solid %(border)s;font-size:14px;padding:7px}
        #sidebar QPushButton:hover {background:%(rowHover)s}
        QTreeView::item {height:38px}
        """ % c)
        self.brand.setPixmap(glyph('folder',c['accent']).pixmap(26,26))
        self.stock_button.setIcon(glyph('open',c['text']))
        self.search_icon.setIcon(glyph('search',c['textSub']))
        for key,b in self.buttons.items():
            b.setIcon(glyph(key,c['text']))
        for i in range(self.places.count()):
            item=self.places.item(i)
            item.setIcon(glyph(item.data(257),c['text']))
        folder=SHARE/f'icons/Kokage-{f.title()}-{mode.title()}/scalable/places/folder.svg'
        selected = state.get('studio')
        if selected in ('line', 'ink', 'pearl'):
            themed = SHARE / f'icons/Kokage-Studio-{selected}-{mode.title()}/scalable/places/folder.svg'
            if themed.is_file():
                folder = themed
        self.model.folder=G.QIcon(str(folder))
        self.tabs.update()
        for i in range(self.tabs.count()):
            t=self.tabs.widget(i)
            for v in (t.grid,t.table):
                v.viewport().update()
        if self.tabs.count():
            self.preview()

    def edit_path(self):
        self.location.setText(str(self.tab().path))
        self.address.setCurrentIndex(1)
        self.location.setFocus()
        self.location.selectAll()

    def count_items(self,*_):
        t=self.tab()
        if t:
            n=t.proxy.rowCount(t.grid.rootIndex())
            self.count.setText(f'{n:,}개 항목' if not t.filter else f'검색 결과 {n:,}개')

    def breadcrumb(self,path):
        while self.trail.count():
            w=self.trail.takeAt(0).widget()
            if w:
                w.hide()
                w.deleteLater()
        names={Path(self.places.item(i).data(Qt.ItemDataRole.UserRole)):self.places.item(i).text().strip()
               for i in range(self.places.count())}
        chain=[path]
        while chain[-1] not in (HOME,Path('/')) and len(chain)<3:
            chain.append(chain[-1].parent)
        for part in reversed(chain):
            if part!=chain[-1]:
                self.trail.addWidget(label(' › ','muted'))
            b=W.QPushButton()
            name=names.get(part,part.name or '/')
            b.setText(b.fontMetrics().elidedText(name,Qt.TextElideMode.ElideMiddle,112).replace('&','&&'))
            b.setToolTip(str(part))
            if part==path:
                b.clicked.connect(self.edit_path)
            else:
                b.clicked.connect(lambda _,p=part:self.tab().visit(p))
            self.trail.addWidget(b)
        self.trail.addStretch()
        self.address.setCurrentIndex(0)
        self.trail.activate()
        title=names.get(path,path.name or '/')
        self.heading.setText(self.heading.fontMetrics().elidedText(title,Qt.TextElideMode.ElideMiddle,330))
        self.heading.setToolTip(str(path))
        disk=Q.QStorageInfo(str(path))
        valid=disk.isReady() and disk.bytesTotal()>0
        self.space.setVisible(valid)
        self.meter.setVisible(valid)
        if valid:
            self.space.setText(Q.QLocale().formattedDataSize(disk.bytesAvailable())+' 사용 가능')
            self.meter.setValue(round(100*(1-disk.bytesAvailable()/disk.bytesTotal())))

    def tab(self):
        return self.tabs.currentWidget()
    def add(self,path=None):
        if not isinstance(path,Path):
            path=self.tab().path
        t=Tab(self,path)
        self.tabs.addTab(t,path.name or '/')
        self.tabs.setCurrentWidget(t)
        self.sync()
    def close_tab(self,i):
        if self.tabs.count()<=1:
            self.close()
            return
        old=self.tabs.widget(i)
        self.tabs.removeTab(i)
        old.deleteLater()
    def sync(self,*args):
        t=self.tab()
        if not t:
            return
        self.tabs.setTabText(self.tabs.currentIndex(),t.path.name or '/')
        self.location.setText(str(t.path))
        for i in range(self.places.count()):
            if self.places.item(i).data(Qt.ItemDataRole.UserRole)==str(t.path):
                self.places.setCurrentRow(i)
                break
        else:
            self.places.setCurrentRow(-1)
        self.search.setText(t.filter)
        self.back.setEnabled(bool(t.history))
        self.view(bool(t.stack.currentIndex()))
        self.breadcrumb(t.path)
        self.count_items()
        self.message.setText('  읽기 전용   ·   복사와 이동은 파일 관리자에서 할 수 있어요.')
        self.preview()
    def view(self,checked):
        self.tiles.setChecked(not checked)
        self.listed.setChecked(checked)
        self.tab().stack.setCurrentIndex(int(checked))
    def go_back(self):
        t=self.tab()
        if t.history:
            t.visit(t.history.pop(),False)
    def query(self,s):
        t=self.tab()
        t.filter=s
        t.proxy.setFilterFixedString(s)
        self.count_items()
        self.preview()
    def stock(self):
        result=Q.QProcess.startDetached('/usr/bin/kokage-files',[str(self.tab().path)])
        if not (result[0] if isinstance(result,tuple) else result):
            self.message.setText('기존 탐색기를 시작할 수 없습니다.')
    def loaded(self,path,width,image):
        if width==480 and self.tab() and self.tab().selected()==Path(path) and self.details.isChecked() and not image.isNull():
            self.picture.setPixmap(G.QPixmap.fromImage(image).scaledToWidth(238,Qt.TransformationMode.SmoothTransformation))
    def preview(self,*args):
        self.info.setVisible(self.details.isChecked())
        self.picture.clear()
        self.caption.setText('선택한 항목 없음')
        if not self.tab() or not self.details.isChecked():
            return
        p=self.tab().selected()
        if p:
            info=Q.QFileInfo(str(p))
            kind='폴더' if info.isDir() else Q.QLocale().formattedDataSize(info.size())
            self.caption.setText(p.name+'\n\n'+kind+'\n'+info.lastModified().toString('yyyy.MM.dd  HH:mm'))
            pix=self.model.thumb(str(p),480)
            if pix:
                self.picture.setPixmap(pix.scaledToWidth(238,Qt.TransformationMode.SmoothTransformation))


if __name__=='__main__':
    if os.geteuid()==0:
        sys.exit('일반 사용자로 실행하세요.')
    app=W.QApplication(sys.argv)
    G.QPixmapCache.setCacheLimit(32768)
    if hasattr(G.QImageReader,'setAllocationLimit'):
        G.QImageReader.setAllocationLimit(96)
    win=Browser(Path(sys.argv[1]) if len(sys.argv)>1 else HOME)
    win.show()
    sys.exit(app.exec())
