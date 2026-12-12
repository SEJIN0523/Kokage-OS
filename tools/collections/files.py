"""Kokage Files. Optional read-only local browser, never takes over the desktop."""
import os
from pathlib import Path
import sys
from preview import Q, G, W, HOME, SHARE, color_set, preferences, style, label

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


class Names(Q.QSortFilterProxyModel):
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
        self.grid=W.QListView()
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
        nav.addWidget(label('  파일','title'))
        nav.addSpacing(22)
        self.places=W.QListWidget()
        self.places.setFrameShape(W.QFrame.Shape.NoFrame)
        for name,key,icon in [('홈','HomeLocation','user-home'),('바탕 화면','DesktopLocation','user-desktop'),
                              ('다운로드','DownloadLocation','folder-download'),('문서','DocumentsLocation','folder-documents'),
                              ('사진','PicturesLocation','folder-pictures'),('음악','MusicLocation','folder-music')]:
            d=Q.QStandardPaths.writableLocation(getattr(Q.QStandardPaths.StandardLocation,key))
            if d and Path(d).is_dir():
                item=W.QListWidgetItem(G.QIcon.fromTheme(icon),'  '+name)
                item.setData(Qt.ItemDataRole.UserRole,d)
                item.setSizeHint(Q.QSize(140,42))
                self.places.addItem(item)
        self.places.itemActivated.connect(lambda i:self.tab().visit(i.data(Qt.ItemDataRole.UserRole)))
        self.places.itemClicked.connect(lambda i:self.tab().visit(i.data(Qt.ItemDataRole.UserRole)))
        nav.addWidget(self.places)
        stock=W.QPushButton('기존 탐색기로 열기')
        stock.clicked.connect(self.stock)
        nav.addWidget(stock)
        outer.addWidget(side)
        right=W.QVBoxLayout()
        right.setContentsMargins(22,19,22,15)
        right.setSpacing(14)
        outer.addLayout(right,1)
        bar=W.QHBoxLayout()
        right.addLayout(bar)
        def btn(name,key,fn,check=False):
            b=W.QToolButton()
            b.setText(name)
            b.setToolTip(name)
            b.setAccessibleName(name)
            b.setCheckable(check)
            icon=G.QIcon.fromTheme(key)
            if not icon.isNull():
                b.setIcon(icon)
            b.clicked.connect(fn)
            bar.addWidget(b)
            return b
        self.back=btn('뒤로','go-previous',self.go_back)
        btn('위로','go-up',lambda:self.tab().visit(self.tab().path.parent))
        self.location=W.QLineEdit()
        self.location.setAccessibleName('폴더 경로')
        self.location.returnPressed.connect(lambda:self.tab().visit(os.path.expanduser(self.location.text())))
        bar.addWidget(self.location,1)
        self.search=W.QLineEdit()
        self.search.setAccessibleName('이름 검색')
        self.search.setPlaceholderText('파일 검색')
        self.search.setMaximumWidth(168)
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.query)
        bar.addWidget(self.search)
        btn('새 탭','tab-new',self.add)
        self.listed=btn('목록','view-list-details',self.view,True)
        self.details=btn('미리보기','document-preview',self.preview,True)
        split=W.QSplitter()
        split.addWidget(self.tabs)
        self.info=W.QFrame()
        details=W.QVBoxLayout(self.info)
        self.picture=label('')
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.caption=label('')
        self.caption.setWordWrap(True)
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
                         ('Ctrl+L',self.location.setFocus),('Ctrl+F',self.search.setFocus),('Alt+Left',self.go_back),
                         ('Ctrl+I',self.details.click),('Alt+Up',lambda:self.tab().visit(self.tab().path.parent))]:
            shortcut(G.QKeySequence(key),self).activated.connect(slot)

    def reload(self,*args):
        state=preferences()
        f=state.get('theme','lumen')
        mode=state.get('variant','light')
        if f not in ('lumen','shizuku'):
            f='lumen'
        if mode not in ('light','dark'):
            mode='light'
        style(self,f,mode)
        folder=SHARE/f'icons/Kokage-{f.title()}-{mode.title()}/scalable/places/folder.svg'
        self.model.folder=G.QIcon(str(folder))
        self.tabs.update()
        for i in range(self.tabs.count()):
            t=self.tabs.widget(i)
            for v in (t.grid,t.table):
                v.viewport().update()
        if self.tabs.count():
            self.preview()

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
        self.listed.setChecked(bool(t.stack.currentIndex()))
        self.message.setText('읽기 전용   ·   파일 변경은 기존 탐색기에서 가능합니다.')
        self.preview()
    def view(self,checked):
        self.tab().stack.setCurrentIndex(int(checked))
    def go_back(self):
        t=self.tab()
        if t.history:
            t.visit(t.history.pop(),False)
    def query(self,s):
        t=self.tab()
        t.filter=s
        t.proxy.setFilterFixedString(s)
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
