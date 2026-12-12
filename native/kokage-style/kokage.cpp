// Original Kokage Qt 6 adapter. Fusion retains accessibility and control semantics.
#include <QApplication>
#include <QStylePlugin>
#include <QStyleFactory>
#include <QProxyStyle>
#include <QPainter>
#include <QStyleOption>
#include <QFileInfo>
#include <QLabel>
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>
#include <QEvent>
#include <QWidget>
#include <QPainterPath>
#include <QRegion>
#include <QToolButton>
#include <QTimer>
#include <QLayout>
#include <QScreen>
#include <QSettings>
#include <QStandardPaths>
#include <QToolBar>
#include <QMainWindow>
#include <QSplitter>
#include <QHBoxLayout>
#include <QResizeEvent>
#include <QMenu>
#include <QProcess>
#include <QAction>
#include <QAbstractSpinBox>
#include <QComboBox>
#include <QDateTime>
#include <QListView>
#include <QTreeView>
#include <QTabBar>
#include <QSlider>
#include <QScrollBar>
#include <QCheckBox>
#include <QRadioButton>
#include <QLineEdit>
#include <QDialog>
#include <QDialogButtonBox>
#include <QPushButton>
#include <QHeaderView>
#include <QCalendarWidget>
#include <QStatusBar>
#include <QTextCharFormat>
#include "kit.h"
#include "taskbar.h"
#include "livetheme.h"
#if QT_CONFIG(xcb)
#include <xcb/xcb.h>
#endif
#include <cstdlib>
#include <cstring>

// Plasma (legacy) used upstream Breeze for every control. The LXQt + KWin
// session draws all controls with the Kokage painters over Fusion.
static bool legacyNative() {
    return qEnvironmentVariable("KOKAGE_STYLE_BASE")=="Breeze" && qEnvironmentVariable("KOKAGE_LXQT_KWIN")!="1";
}
static QStyle *kokageBaseStyle() {
    QStyle *style=QStyleFactory::create(legacyNative()?"Breeze":"Fusion");
    return style?style:QStyleFactory::create("Fusion");
}
// Native actions remain owned by the file manager. No selection, history,
// clipboard, mounting or file operations are implemented by the style.
class FolderHeading final : public QWidget {
    QLabel *brand=nullptr, *title=nullptr;
    QList<QToolButton *> tools;
    void arrange() {
        const int size=width();
        brand->setVisible(size>=720);
        for (auto *button:tools)
            button->setToolButtonStyle(size>=820 ? Qt::ToolButtonTextBesideIcon : Qt::ToolButtonIconOnly);
        const auto folder=window()->windowTitle();
        title->setText(title->fontMetrics().elidedText(folder,Qt::ElideMiddle,qMax(30,title->width()-4)));
        title->setAccessibleName(folder);
    }
    void ink() {
        const auto &c=KokageUi::colorsFor(palette());
        for (auto *button:tools)
            button->setIcon(KokageUi::icon(button->property("glyph").toString(),KokageUi::rgb(c.iconBase)));
        auto pal=brand->palette();
        pal.setColor(QPalette::WindowText,KokageUi::rgb(c.accent));
        brand->setPalette(pal);
    }
public:
    explicit FolderHeading(QMainWindow *win,QWidget *parent):QWidget(parent) {
        auto *line=new QHBoxLayout(this);
        line->setContentsMargins(16,7,14,7);
        line->setSpacing(9);
        brand=new QLabel(QStringLiteral("파일"),this);
        brand->setFont(KokageUi::roleFont(font(),KokageUi::Tokens::title));
        brand->setMargin(0);
        brand->setIndent(34);
        auto alignPane=[this,win]{
            auto *pane=win->findChild<QWidget *>("sidePane");
            brand->setFixedWidth(pane && pane->isVisible() ? qBound(120,pane->width(),300) : 136);
        };
        alignPane();
        if (auto *split=win->findChild<QSplitter *>("splitter"))
            connect(split,&QSplitter::splitterMoved,this,alignPane);
        line->addWidget(brand);
        title=new QLabel(this);
        title->setTextFormat(Qt::PlainText);
        title->setFont(KokageUi::roleFont(font(),KokageUi::Tokens::title));
        title->setSizePolicy(QSizePolicy::Ignored,QSizePolicy::Preferred);
        line->addWidget(title,1);
        auto action=[this,line,win](const char *id,const char *glyph,const QString &label){
            auto *original=win->findChild<QAction *>(QString::fromLatin1(id));
            if (!original) return;
            auto *b=new QToolButton(this);
            b->setAutoRaise(true);
            b->setProperty("glyph",QString::fromLatin1(glyph));
            b->setText(label);
            b->setIconSize(QSize(18,18));
            b->setAccessibleName(label);
            b->setMinimumHeight(34);
            b->setFocusPolicy(Qt::StrongFocus);
            auto sync=[original,b,label]{
                b->setEnabled(original->isEnabled());
                b->setVisible(original->isVisible());
                b->setCheckable(original->isCheckable());
                b->setChecked(original->isChecked());
                b->setToolTip(label+"  "+original->shortcut().toString(QKeySequence::NativeText));
            };
            connect(original,&QAction::changed,b,sync);
            connect(original,&QObject::destroyed,b,&QWidget::hide);
            connect(b,&QToolButton::clicked,original,&QAction::trigger);
            tools.append(b);
            line->addWidget(b);
            sync();
        };
        action("actionNewFolder","folder",QStringLiteral("새 폴더"));
        action("actionNewTab","plus",QStringLiteral("새 탭"));
        action("actionFindFiles","search",QStringLiteral("검색"));
        action("actionSplitView","columns",QStringLiteral("분할"));
        connect(win,&QWidget::windowTitleChanged,this,[this]{arrange();});
        setSizePolicy(QSizePolicy::Expanding,QSizePolicy::Preferred);
        ink();
        QTimer::singleShot(0,this,[this,alignPane]{alignPane();arrange();});
    }
    void resizeEvent(QResizeEvent *) override {arrange();}
    void changeEvent(QEvent *ev) override {
        QWidget::changeEvent(ev);
        if (brand && (ev->type()==QEvent::PaletteChange || ev->type()==QEvent::ApplicationPaletteChange)) ink();
    }
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        const auto &c=KokageUi::colorsFor(palette());
        if (brand->isVisible())
            KokageUi::paintIcon(p,QStringLiteral("folder"),QRectF(18,height()/2.-11,22,22),KokageUi::rgb(c.accent));
    }
};

class KokageStyle final : public QProxyStyle {
    bool nativeWidgets=legacyNative();
public:
    KokageStyle() : QProxyStyle(kokageBaseStyle()) {
        setObjectName("Kokage");
    }
    void clipPanel(QWidget *w) {
        QPainterPath path;
        const qreal radius=qobject_cast<QMenu *>(w)?KokageUi::Tokens::radiusControl:12;
        path.addRoundedRect(QRectF(w->rect()),radius,radius);
        w->setMask(QRegion(path.toFillPolygon().toPolygon()));
    }
    void notificationShape(QWidget *area) {
        // Exclude transparent gaps as well as corners without a compositor.
        QRegion region;
        for(auto *child:area->findChildren<QWidget *>()) {
            if(child->objectName()!="Notification" || !child->isVisible())continue;
            QPainterPath shape;shape.addRoundedRect(QRectF(QPointF(child->mapTo(area,QPoint())),QSizeF(child->size())),6,6);
            region|=QRegion(shape.toFillPolygon().toPolygon());
        }
        if(!region.isEmpty())area->setMask(region.intersected(area->rect()));
    }
    void filesToolbar(QWidget *w) {
        auto *bar=qobject_cast<QToolBar *>(w);
        if(!bar || bar->property("kokageFilesReady").toBool())return;
        auto *window=bar->window();auto *go=window->findChild<QAction *>("actionGo");
        if(!go || !window->findChild<QAction *>("actionComputer"))return;
        bar->setProperty("kokageFilesReady",true);
        window->setProperty("kokageFilesWindow",true);
        if(auto *root=window->findChild<QAction *>("actionOpenAsRoot"))root->setVisible(false);
        // Native actions/shortcuts survive; file operations stay in libfm-qt.
        for(const auto &name:{"actionThumbnailView","actionCompactView","actionNewTab"})
            if(auto *a=window->findChild<QAction *>(name))bar->removeAction(a);
        auto *computer=new QAction(QIcon::fromTheme("computer"),QStringLiteral("내 컴퓨터 · 저장장치"),bar);
        computer->setObjectName("kokageStorageOverview");
        connect(computer,&QAction::triggered,bar,[]{QProcess::startDetached("kokage-control",{"--page","storage"});});
        bar->insertAction(go,computer);bar->setIconSize(QSize(20,20));
        bar->setContentsMargins(6,6,6,6);
        if (auto *main=qobject_cast<QMainWindow *>(window); main && !nativeWidgets
            && !main->findChild<QToolBar *>("kokageFolderTools")) {
            auto *tools=new QToolBar(QStringLiteral("폴더 작업"),main);
            tools->setObjectName(QStringLiteral("kokageFolderTools"));
            tools->setMovable(false);
            tools->setFloatable(false);
            main->addToolBarBreak(Qt::TopToolBarArea);
            main->addToolBar(Qt::TopToolBarArea,tools);
            tools->addWidget(new FolderHeading(main,tools));
        }
        for(auto *a:bar->actions()) {
            if(a->objectName()=="actionGo")bar->removeAction(a);
        }
        // Keep the native style in charge of palette inheritance. A window-wide
        // stylesheet captured Fusion's initial light palette in QStyleSheetStyle;
        // QApplication::setPalette then left the folder viewport and path stale.
        // Geometry is configured natively, without replacing user stylesheets.
        if (auto *status=window->findChild<QStatusBar *>()) status->setContentsMargins(8,3,8,3);
        // Keep native tab navigation, close buttons, editable paths and file delegates.
        // Palette references follow live light/dark changes without another stylesheet.
        for (auto *tabs:window->findChildren<QTabBar *>()) {
            tabs->setExpanding(false);
            tabs->setElideMode(Qt::ElideMiddle);
            tabs->setUsesScrollButtons(true);
        }
        if(!window->isMaximized() && !window->isFullScreen() && window->screen()) {
            const auto room=window->screen()->availableGeometry().adjusted(12,12,-12,-12);
            const int frame=qMax(36,window->frameGeometry().height()-window->height());
            window->resize(qMin(window->width(),room.width()),qMin(window->height(),qMax(240,room.height()-frame)));
        }
    }
    // lxqt-leave: frameless dialog with an icon list. Give it the design's card
    // (surface, 1px border, 12px corners) and 32px tiles. Behaviour is upstream.
    void leaveDialog(QWidget *w) {
        if(!w->property("kokageLeaveReady").toBool()) {
            w->setProperty("kokageLeaveReady",true);
            const auto &c=KokageUi::colorsFor(w->palette());
            const auto hex=[](unsigned value){return QColor::fromRgba(value).name();};
            w->setStyleSheet(QStringLiteral(
                "#LeaveDialog{background-color:%1;border:1px solid %2;border-radius:12px;}"
                "#LeaveDialog #label{color:%3;padding:8px 4px 0 4px;}"
                "#LeaveDialog #listWidget{background:transparent;}"
                "#LeaveDialog #listWidget::item{color:%3;border:1px solid %2;border-radius:12px;padding:10px 6px;margin:3px;}"
                "#LeaveDialog #listWidget::item:hover{background-color:%4;border-color:%5;}"
                "#LeaveDialog #listWidget::item:focus{border:2px solid %6;}"
                "#LeaveDialog #listWidget::item:disabled{color:%7;}")
                .arg(hex(c.surface),hex(c.border),hex(c.text),hex(c.rowHover),hex(c.strokeStrong),hex(c.focus),hex(c.disabled)));
            for(auto *child:w->children())
                if(auto *list=qobject_cast<QAbstractItemView *>(child)) {
                    list->setIconSize(QSize(32,32));
                    // Upstream paints the list with palette(window); keep the card surface.
                    list->setStyleSheet(QStringLiteral("#listWidget{background:transparent;} QAbstractItemView{activate-on-singleclick:1;}"));
                }
        }
        QPainterPath path;
        path.addRoundedRect(QRectF(w->rect()),12,12);
        w->setMask(QRegion(path.toFillPolygon().toPolygon()));
    }
    void polishFileConflict(QWidget *dialog) {
        auto *box = dialog->findChild<QDialogButtonBox *>(QStringLiteral("buttonBox"));
        auto *name = dialog->findChild<QLineEdit *>(QStringLiteral("fileName"));
        if (!box || !name) return;
        auto *overwrite = box->button(QDialogButtonBox::Ok);
        auto *cancel = box->button(QDialogButtonBox::Cancel);
        if (!overwrite || !cancel) return;

        // libfm-qt uses Ok for Overwrite and enables it again if the name is restored.
        // Keep Enter safe in the filename field and leave the native Rename default
        // active when the name changes. An explicitly focused Overwrite still works.
        const auto preferCancel = [overwrite, cancel] {
            if (overwrite->isEnabled() && !overwrite->hasFocus()) cancel->setDefault(true);
        };
        preferCancel();
        connect(name, &QLineEdit::textChanged, this, preferCancel);
    }
    // libfm-qt sets an explicit palette on PlacesView. LXQt can update its
    // parent before the file watcher sees the marker, including cases where
    // the application's palette already matches and the watcher has no work.
    static void syncPlaces(QWidget *pane) {
        if (!pane || !pane->inherits("Fm::SidePane")) return;
        const auto palette = pane->palette();
        if (!KokageUi::themeFor(palette)) return;
        for (auto *view : pane->findChildren<QAbstractItemView *>()) {
            if (!view->inherits("Fm::PlacesView") || !KokageUi::themeFor(view->palette())) continue;
            if (view->testAttribute(Qt::WA_SetPalette)) view->setPalette(QPalette());
            view->viewport()->setBackgroundRole(QPalette::Window);
            view->setIconSize(QSize(20,20));
            view->viewport()->update();
        }
    }
    // Keep LXQt's original strut and input routing. Size the visible capsule
    // from the actual running / pinned buttons after the taskbar groups settle.
    static void centerDock(QWidget *panel) {
        if (!panel->isVisible() || panel->width()<180 || panel->height()!=62 ||
            panel->objectName()!=QStringLiteral("LXQtPanel panel2")) return;
        static const bool studio=[]{
            QSettings cfg(QStandardPaths::writableLocation(QStandardPaths::ConfigLocation)+"/lxqt/panel.conf",QSettings::IniFormat);
            return cfg.value("panel2/plugins").toStringList().join(",").remove(' ')=="quicklaunch,taskbar"
                    && cfg.value("panel2/position").toString().compare("Bottom",Qt::CaseInsensitive)==0;
        }();
        if (!studio) return;
        QRect items;
        int buttonCount=0;
        for (auto *b:panel->findChildren<QToolButton *>()) {
            if (!b->isVisibleTo(panel) || b->window()!=panel || b->width()<5) continue;
            if (!KokageTaskbar::isLauncher(b) && !KokageTaskbar::isTaskButton(b) && !KokageTaskbar::isTaskGroup(b)) continue;
            items |= QRect(b->mapTo(panel,QPoint()),b->size());
            ++buttonCount;
        }
        auto *back=panel->findChild<QWidget *>("BackgroundWidget");
        auto *row=back && back->layout() ? back->layout() : panel->layout();
        if (!row) return;
        const auto m=row->contentsMargins();
        if (!panel->property("studioInset").isValid()) panel->setProperty("studioInset",m.left());
        const int base=panel->property("studioInset").toInt();
        const int available=panel->width();
        int target=base;
        if (!items.isEmpty() && buttonCount*48<available-20 && items.width()<available-20)
            target=qBound(base,m.left()+(available-items.width())/2-items.left(),available/2);
        const int shapeKey=buttonCount+available*10000;
        if (panel->property("dockShapeKey").toInt()!=shapeKey) {
            panel->setProperty("dockShapeKey",shapeKey);
            panel->setProperty("insetPass",0);
        }
        if (qAbs(target-m.left())>1 && panel->property("insetPass").toInt()<2) {
            panel->setProperty("insetPass",panel->property("insetPass").toInt()+1);
            row->setContentsMargins(target,m.top(),m.right(),m.bottom());
            row->activate();
            // Keep the previous mask until the new one is ready. Clearing it
            // here exposes the full strut when a task group appears.
            QTimer::singleShot(30,panel,[panel]{centerDock(panel);});
            return;
        }
        QRect capsule=panel->rect();
        if (!items.isEmpty()) {
            capsule.setLeft(qMax(0,items.left()-10));
            capsule.setRight(qMin(available-1,items.right()+10));
        }
        QPainterPath shape;
        shape.addRoundedRect(QRectF(capsule),16,16);
        auto mask=QRegion(shape.toFillPolygon().toPolygon());
        if (!mask.isEmpty() && mask!=panel->mask()) panel->setMask(mask);
    }
    static void queueDock(QWidget *w) {
        auto *panel=w->window();
        if (panel->objectName()!="LXQtPanel panel2" || panel->property("dockPending").toBool()) return;
        panel->setProperty("dockPending",true);
        QTimer::singleShot(55,panel,[panel] {
            panel->setProperty("dockPending",false);
            centerDock(panel);
        });
    }
    bool eventFilter(QObject *object,QEvent *event) override {
        auto *w=qobject_cast<QWidget *>(object);
        if (w && (event->type()==QEvent::Show || event->type()==QEvent::Hide || event->type()==QEvent::Resize
                  || event->type()==QEvent::LayoutRequest || event->type()==QEvent::Move))
            queueDock(w);
        if (w && (event->type()==QEvent::Show || event->type()==QEvent::Hide)
            && w->window()->objectName()=="LXQtPanel panel2" && !w->window()->property("dockSettle").toBool()) {
            auto *panel=w->window();
            panel->setProperty("dockSettle",true);
            QTimer::singleShot(400,panel,[panel]{
                panel->setProperty("dockSettle",false);
                centerDock(panel);
            });
        }
        if (w && w->inherits("Fm::SidePane") &&
            (event->type() == QEvent::PaletteChange || event->type() == QEvent::Show ||
             event->type() == QEvent::ThemeChange)) {
            syncPlaces(w);
            QTimer::singleShot(0, w, [w] { syncPlaces(w); });
        }
        if(w && w->objectName()=="LeaveDialog" && (event->type()==QEvent::Show || event->type()==QEvent::Resize))
            leaveDialog(w);
        if(w && w->objectName()=="toolBar" && event->type()==QEvent::Show)
            QTimer::singleShot(0,w,[this,w]{filesToolbar(w);});
        if(w && (w->objectName()=="NotificationArea" || w->objectName()=="Notification")
            && (event->type()==QEvent::Show || event->type()==QEvent::Resize || event->type()==QEvent::Hide)) {
            auto *area=w->window();QTimer::singleShot(0,area,[this,area]{notificationShape(area);});
        }
        if (w && w->objectName()=="TopLevelFancyMenu" && event->type()==QEvent::Show) {
            const auto about=QCoreApplication::translate("LXQtFancyMenuWindow","About LXQt");
            for (auto *button:w->findChildren<QToolButton *>())
                if (button->text()==about || button->icon().name()=="lxqt-about") button->hide();
        }
        if (w && w->objectName()=="TopLevelFancyMenu"
            && (event->type()==QEvent::Show || event->type()==QEvent::Resize)
            && !w->property("kokagePopupPending").toBool()) {
            w->setProperty("kokagePopupPending",true);
            QTimer::singleShot(0,w,[w]() {
                w->setProperty("kokagePopupPending",false);
                if (!w->isVisible() || !w->screen()) return;
                // Upstream positions from sizeHint before stylesheet size/scale is final.
                // Anchor the actual popup to the start button on the actual taskbar.
                QWidget *bar=nullptr;
                for (auto *top:QApplication::topLevelWidgets()) {
                    if (!top->objectName().startsWith("LXQtPanel") || !top->isVisible() || top->screen()!=w->screen()) continue;
                    if (top->findChild<QWidget *>("FancyMenu") || top->findChild<QWidget *>("MainMenu")) {bar=top;break;}
                    if (!bar || top->width()>bar->width()) bar=top;
                }
                if (!bar) return;
                const auto screen=w->screen()->availableGeometry().adjusted(8,8,-8,-8);
                const auto anchor=bar->geometry();
                const bool bottom=anchor.center().y()>w->screen()->geometry().center().y();
                const int left=qBound(screen.left(),anchor.left()+8,qMax(screen.left(),screen.right()-w->width()+1));
                const int top=bottom?qBound(screen.top(),anchor.top()-w->height()-8,qMax(screen.top(),screen.bottom()-w->height()+1))
                                    :qBound(screen.top(),anchor.bottom()+9,qMax(screen.top(),screen.bottom()-w->height()+1));
                if (w->pos()!=QPoint(left,top)) w->move(left,top);
            });
        }
        if (w && (w->objectName()=="TopLevelFancyMenu" || qobject_cast<QMenu *>(w))
            && (event->type()==QEvent::Resize || event->type()==QEvent::Show)) {
            clipPanel(w);
        }
        return QProxyStyle::eventFilter(object,event);
    }
    // The top bar's date opens LXQt's world-clock popup, a stock QCalendarWidget with a
    // grid, week numbers and bold red weekends. Kokage's calendar (2026-12-09): no grid or
    // week column, quiet day names, Saturday blue and Sunday red as Korean calendars print
    // them, today in the accent, the chosen day as a round accent cell, a borderless
    // "2026년 12월" header with plain arrows. Applied to every QCalendarWidget.
    static void styleCalendar(QCalendarWidget *cal) {
        if (cal->property("kokageCalendar").toBool()) return;
        cal->setProperty("kokageCalendar", true);
        const auto &c = KokageUi::colorsFor(cal->palette());
        const auto hex = [](unsigned v) { return QColor::fromRgb(v).name(); };
        cal->setGridVisible(false);
        cal->setVerticalHeaderFormat(QCalendarWidget::NoVerticalHeader);
        cal->setHorizontalHeaderFormat(QCalendarWidget::ShortDayNames);
        // Cells otherwise paint Base/AlternateBase blocks over the popup surface.
        QTextCharFormat plain;
        plain.setBackground(QColor(Qt::transparent));
        plain.setForeground(QColor::fromRgb(c.text));
        plain.setFontWeight(QFont::Normal);
        for (int d = Qt::Monday; d <= Qt::Friday; ++d) cal->setWeekdayTextFormat(Qt::DayOfWeek(d), plain);
        QTextCharFormat saturday = plain, sunday = plain;
        saturday.setForeground(QColor::fromRgb(c.link));
        sunday.setForeground(QColor::fromRgb(c.danger));
        cal->setWeekdayTextFormat(Qt::Saturday, saturday);
        cal->setWeekdayTextFormat(Qt::Sunday, sunday);
        QTextCharFormat header;
        header.setBackground(QColor(Qt::transparent));
        header.setForeground(QColor::fromRgb(c.textSub));
        header.setFontWeight(QFont::Normal);
        cal->setHeaderTextFormat(header);
        QTextCharFormat today;
        today.setForeground(QColor::fromRgb(c.accent));
        today.setFontWeight(QFont::Bold);
        cal->setDateTextFormat(QDate::currentDate(), today);
        cal->setStyleSheet(QStringLiteral(
            "QWidget#qt_calendar_navigationbar { background: transparent; border: none; padding: 4px 2px 6px 2px; }"
            "QWidget#qt_calendar_navigationbar QToolButton { background: transparent; border: none; border-radius: 6px;"
            "  color: %1; font-weight: 600; font-size: 11pt; padding: 4px 8px; qproperty-iconSize: 16px 16px; }"
            "QWidget#qt_calendar_navigationbar QToolButton:hover { background: %2; }"
            "QWidget#qt_calendar_navigationbar QToolButton::menu-indicator { image: none; width: 0; }"
            "QWidget#qt_calendar_navigationbar QSpinBox { border: none; background: %2; color: %1; border-radius: 6px; }"
            "QAbstractItemView#qt_calendar_calendarview { background: transparent; border: none; outline: 0;"
            "  selection-background-color: %3; selection-color: %4; }")
            .arg(hex(c.text), hex(c.rowHover), hex(c.accent), hex(c.onAccent)));
    }

    void polish(QWidget *w) override {
        QProxyStyle::polish(w);
        // An empty quick launch shows "Drop application icons here" as two lines
        // in the bar; the start menu's pin action replaces it, so keep it out of sight.
        if (w->objectName() == QLatin1String("QuickLaunchPlaceHolder")) {
            // Keep a slim, empty drop zone: dragging an app here pins it.
            if (auto *label = qobject_cast<QLabel *>(w)) label->clear();
            w->setMaximumWidth(24);
        }
        // polish(QApplication *) is not called for every way a style is set.
        if (!nativeWidgets) KokageLiveTheme::Watcher::install();
        if (auto *calendar = qobject_cast<QCalendarWidget *>(w)) styleCalendar(calendar);
        if (w->objectName()=="LXQtPanel panel2" || KokageTaskbar::isLauncher(w)
            || KokageTaskbar::isTaskGroup(w) || KokageTaskbar::isTaskButton(w)) {
            w->installEventFilter(this);
            queueDock(w);
        }
        if(!nativeWidgets) {
            // Hover feedback for every control the Kokage painters shade.
            if (qobject_cast<QAbstractButton *>(w) || qobject_cast<QComboBox *>(w) || qobject_cast<QAbstractSpinBox *>(w)
                || qobject_cast<QScrollBar *>(w) || qobject_cast<QSlider *>(w) || qobject_cast<QTabBar *>(w)
                || qobject_cast<QLineEdit *>(w) || qobject_cast<QHeaderView *>(w))
                w->setAttribute(Qt::WA_Hover);
            if (auto *view = qobject_cast<QAbstractItemView *>(w)) view->viewport()->setAttribute(Qt::WA_Hover);
        }
        if(nativeWidgets && qEnvironmentVariable("KOKAGE_LXQT_KWIN")!="1") {
            if(w->objectName()=="toolBar")w->installEventFilter(this);
            return;
        }
        if (w->inherits("Fm::SidePane")) {
            w->installEventFilter(this);
            if (w->layout()) {
                w->layout()->setContentsMargins(9,8,9,6);
                w->layout()->setSpacing(8);
            }
        }
        if (w->inherits("Fm::FolderViewTreeView")) {
            auto *tree=qobject_cast<QTreeView *>(w);
            if (tree) {
                tree->setFrameShape(QFrame::NoFrame);
                tree->setVerticalScrollMode(QAbstractItemView::ScrollPerPixel);
                tree->setAlternatingRowColors(false);
                if (tree->iconSize().width()<24) tree->setIconSize(QSize(24,24));
            }
        }
        if (auto *dialog=qobject_cast<QDialog *>(w); dialog && dialog->layout() &&
            (w->inherits("Fm::RenameDialog") || w->inherits("QMessageBox") || w->inherits("QFileDialog"))) {
            dialog->layout()->setContentsMargins(22,20,22,18);
            dialog->layout()->setSpacing(14);
        }
        if (w->inherits("Fm::RenameDialog")) polishFileConflict(w);
        if (w->objectName()=="TopLevelFancyMenu" || qobject_cast<QMenu *>(w)) {
            w->installEventFilter(this);
            clipPanel(w);
        }
        // One icon per application on the taskbar (see taskbar.h).
        if (auto *button=qobject_cast<QToolButton *>(w)) {
            if (auto *coordinator = KokageTaskbar::Coordinator::instance()) {
                if (KokageTaskbar::isLauncher(button)) coordinator->addLauncher(button);
                else if (KokageTaskbar::isTaskGroup(button)) coordinator->addGroup(button);
            }
        }
        if(w->objectName()=="NotificationArea" || w->objectName()=="Notification" || w->objectName()=="toolBar"
           || w->objectName()=="LeaveDialog")
            w->installEventFilter(this);
        if(w->objectName()=="NotificationArea") {
            w->setBackgroundRole(QPalette::Window);w->setAutoFillBackground(true);
        }
        if (auto *button=qobject_cast<QToolButton *>(w)) {
            if (button->icon().name()=="lxqt-about") {
                for (auto *parent=w->parentWidget();parent;parent=parent->parentWidget()) {
                    if (parent->objectName()=="TopLevelFancyMenu") {button->hide();break;}
                }
            }
        }
    }
    void polish(QApplication *app) override {
        QProxyStyle::polish(app);
        if (!nativeWidgets) KokageLiveTheme::Watcher::install();
    }
    void polish(QPalette &palette) override { QProxyStyle::polish(palette); }
    void unpolish(QWidget *w) override {
        w->removeEventFilter(this);
        if (w->inherits("Fm::RenameDialog")) {
            if (auto *name = w->findChild<QLineEdit *>(QStringLiteral("fileName"))) name->disconnect(this);
        }
        if (w->objectName()=="TopLevelFancyMenu") w->clearMask();
        QProxyStyle::unpolish(w);
    }

    QIcon standardIcon(StandardPixmap icon,const QStyleOption *option=nullptr,const QWidget *widget=nullptr) const override {
        if(icon==SP_TitleBarCloseButton || icon==SP_DialogCloseButton) {
            const auto close=QIcon::fromTheme("window-close");if(!close.isNull())return close;
        }
        if(!nativeWidgets) {
            const auto &c=KokageUi::colorsFor(option?option->palette:(widget?widget->palette():QApplication::palette()));
            switch(icon) {
            case SP_MessageBoxInformation: return KokageUi::icon("info",rgb(c.accent));
            case SP_MessageBoxQuestion: return KokageUi::icon("info",rgb(c.accent));
            case SP_MessageBoxWarning: return KokageUi::icon("warning",rgb(c.warning));
            case SP_MessageBoxCritical: return KokageUi::icon("error",rgb(c.danger));
            default: break;
            }
        }
        return QProxyStyle::standardIcon(icon,option,widget);
    }
    int pixelMetric(PixelMetric metric, const QStyleOption *opt=nullptr, const QWidget *widget=nullptr) const override {
        if(nativeWidgets)return QProxyStyle::pixelMetric(metric,opt,widget);
        switch (metric) {
        case PM_ButtonMargin: return 14;
        case PM_ButtonDefaultIndicator: case PM_ButtonShiftHorizontal: case PM_ButtonShiftVertical: return 0;
        case PM_DefaultFrameWidth: return 1;
        case PM_ComboBoxFrameWidth: case PM_SpinBoxFrameWidth: return 2;
        case PM_ScrollBarExtent: return KokageUi::Tokens::scrollbarGutter;
        case PM_ScrollBarSliderMin: return 32;
        case PM_SliderThickness: return 28;
        case PM_SliderLength: case PM_SliderControlThickness: return 18;
        case PM_IndicatorWidth: case PM_IndicatorHeight: case PM_ExclusiveIndicatorWidth: case PM_ExclusiveIndicatorHeight: return 18;
        case PM_CheckBoxLabelSpacing: case PM_RadioButtonLabelSpacing: return 8;
        case PM_MenuHMargin: case PM_MenuVMargin: return 7;
        case PM_MenuPanelWidth: return 1;
        case PM_SmallIconSize: case PM_ButtonIconSize: return KokageUi::Tokens::iconInline;
        case PM_ToolBarIconSize: return KokageUi::Tokens::iconToolbar;
        case PM_ToolBarItemSpacing: return widget && widget->property("kokageFilesReady").toBool() ? 6 : 4;
        case PM_ToolBarFrameWidth: return 0;
        case PM_TabBarTabHSpace: return 32;
        case PM_TabBarTabVSpace: return 14;
        case PM_TabBarBaseOverlap: return 0;
        case PM_TabCloseIndicatorWidth: case PM_TabCloseIndicatorHeight: return 20;
        case PM_HeaderMargin: return 8;
        case PM_SplitterWidth: return 6;
        case PM_ToolTipLabelFrameWidth: return 6;
        case PM_MenuBarItemSpacing: return 4;
        case PM_MenuBarHMargin: case PM_MenuBarVMargin: return 2;
        case PM_TextCursorWidth: return 1;
        default: return QProxyStyle::pixelMetric(metric,opt,widget);
        }
    }
    QSize sizeFromContents(ContentsType type, const QStyleOption *opt, const QSize &content,
                           const QWidget *widget=nullptr) const override {
        QSize size=QProxyStyle::sizeFromContents(type,opt,content,widget);
        if(nativeWidgets)return size;
        const int control=KokageUi::Tokens::controlHeight;
        switch(type) {
        case CT_PushButton:
            size.setHeight(qMax(size.height(),control));
            if(const auto *button=qstyleoption_cast<const QStyleOptionButton *>(opt); button && !button->text.isEmpty()) size.setWidth(qMax(size.width(),72));
            break;
        case CT_LineEdit: case CT_ComboBox: case CT_SpinBox:
            size.setHeight(qMax(size.height(),control));
            if(type!=CT_LineEdit)size.setWidth(size.width()+20);
            break;
        case CT_MenuItem:
            if(const auto *item=qstyleoption_cast<const QStyleOptionMenuItem *>(opt)) {
                if(item->menuItemType==QStyleOptionMenuItem::Separator)size.setHeight(item->text.isEmpty()?9:28);
                else {size.setHeight(qMax(size.height(),38));size.setWidth(size.width()+22);}
            }
            break;
        case CT_TabBarTab: size.setHeight(qMax(size.height(),44)); break;
        case CT_ToolButton:
            if (const auto kind = panelKind(widget); kind != NotPanel) {
                const auto *tb = qstyleoption_cast<const QStyleOptionToolButton *>(opt);
                // Tray-side buttons that show text (the battery "79% · 7.8W · 3시간 12분" custom
                // command) need their text's width too; only icon buttons get the fixed square.
                const bool trayText = tb && kind == PanelTray && widget && tb->toolButtonStyle != Qt::ToolButtonIconOnly
                                      && !tb->text.isEmpty();
                const bool word = trayText || (tb && kind == PanelApp && widget
                                  && ((tb->toolButtonStyle != Qt::ToolButtonIconOnly && !tb->text.isEmpty())
                                      || (textBar() && KokageTaskbar::isLauncher(widget))));
                if (tb && !word)
                    size.setWidth(kind == PanelApp ? 44 : 34);
                else if (word) {
                    // Text buttons: the word plus padding (LXQt caps task buttons at buttonWidth).
                    QFont font = widget->font();
                    if (!trayText) font.setWeight(QFont::DemiBold);   // tray text is drawn regular
                    const QFontMetrics fm(font);
                    const bool icon = tb->toolButtonStyle != Qt::ToolButtonTextOnly && !tb->icon.isNull()
                                      && !KokageTaskbar::isTaskButton(widget) && !KokageTaskbar::isLauncher(widget);
                    size.setWidth(KokageTaskbar::isLauncher(widget) && wordWidth() > 0 ? wordWidth()
                                  : fm.horizontalAdvance(panelLabel(tb, widget)) + 28 + (icon ? qRound(fm.height() * 1.05) + 10 : 0));
                }
            }
            break;
        case CT_CheckBox: case CT_RadioButton: size.setHeight(qMax(size.height(),24)); break;
        case CT_ItemViewItem:
            // Give detailed file lists and navigation trees a slightly clearer
            // rhythm; large icons, custom delegates and other list sizes remain intact.
            if (widget && widget->inherits("Fm::PlacesView"))
                size.setHeight(qMax(size.height(),40));
            else if (widget && widget->inherits("Fm::FolderViewTreeView"))
                size.setHeight(qMax(size.height(),44));
            else size.setHeight(qMax(size.height(), qobject_cast<const QTreeView *>(widget) ? 34 : 30));
            break;
        case CT_HeaderSection: size.setHeight(qMax(size.height(),40)); break;
        default: break;
        }
        return size;
    }
    void drawPrimitive(PrimitiveElement pe,const QStyleOption *opt,QPainter *p,const QWidget *widget=nullptr) const override {
        if(nativeWidgets) {QProxyStyle::drawPrimitive(pe,opt,p,widget);return;}
        drawKokagePrimitive(pe,opt,p,widget);
    }
    // ------------------------------------------------------------ Kokage drawing
    // Every stock Qt control is drawn with the same painters as the Kokage UI Kit,
    // so LXQt tools, PCManFM-Qt and Kokage apps share one look. Colors come from
    // the widget palette: Azure maps to the exact tokens, custom palettes are
    // mapped onto the same roles (KokageUi::colorsFor).
    static unsigned stateOf(const QStyleOption *opt) {
        unsigned state = KokageUi::Paint::Normal;
        const bool enabled = opt->state & State_Enabled;
        if (!enabled) state |= KokageUi::Paint::Disabled;
        if (enabled && (opt->state & State_MouseOver)) state |= KokageUi::Paint::Hover;
        if (opt->state & State_Sunken) state |= KokageUi::Paint::Pressed;
        if (opt->state & State_On) state |= KokageUi::Paint::Checked;
        if ((opt->state & State_HasFocus) && (opt->state & State_KeyboardFocusChange)) state |= KokageUi::Paint::Focus;
        if (opt->state & State_ReadOnly) state |= KokageUi::Paint::ReadOnly;
        return state;
    }
    static const KokageUi::Colors &tone(const QStyleOption *opt) { return KokageUi::colorsFor(opt->palette); }
    static QColor rgb(unsigned value) { return KokageUi::rgb(value); }
    static bool insideEditor(const QWidget *widget) {
        return widget && widget->parentWidget() && (qobject_cast<const QAbstractSpinBox *>(widget->parentWidget())
            || qobject_cast<const QComboBox *>(widget->parentWidget()));
    }
    // Light selections need dark text; the palette's HighlightedText is white.
    static void readableSelection(QStyleOption &opt) {
        const auto &c = tone(&opt);
        opt.palette.setColor(QPalette::Highlight, rgb(c.selection));
        opt.palette.setColor(QPalette::HighlightedText, rgb(c.text));
    }
    QRect scrollSlider(const QStyleOptionSlider *bar) const {
        const bool vertical = bar->orientation == Qt::Vertical;
        const int length = vertical ? bar->rect.height() : bar->rect.width();
        const int range = bar->maximum - bar->minimum;
        int slider = range > 0 ? qMax(32, int(qint64(length) * bar->pageStep / (range + bar->pageStep))) : length;
        slider = qMin(slider, length);
        const int position = QStyle::sliderPositionFromValue(bar->minimum, bar->maximum, bar->sliderPosition, length - slider, bar->upsideDown);
        return vertical ? QRect(bar->rect.x(), bar->rect.y() + position, bar->rect.width(), slider)
                        : QRect(bar->rect.x() + position, bar->rect.y(), slider, bar->rect.height());
    }

    QRect subControlRect(ComplexControl control, const QStyleOptionComplex *opt, SubControl sub, const QWidget *widget = nullptr) const override {
        if (nativeWidgets) return QProxyStyle::subControlRect(control, opt, sub, widget);
        if (control == CC_ScrollBar) {
            if (const auto *bar = qstyleoption_cast<const QStyleOptionSlider *>(opt)) {
                const QRect slider = scrollSlider(bar);
                const bool vertical = bar->orientation == Qt::Vertical;
                switch (sub) {
                case SC_ScrollBarGroove: return bar->rect;
                case SC_ScrollBarSlider: return slider;
                case SC_ScrollBarAddLine: case SC_ScrollBarSubLine: return {};
                case SC_ScrollBarSubPage:
                    return vertical ? QRect(bar->rect.left(), bar->rect.top(), bar->rect.width(), slider.top() - bar->rect.top())
                                    : QRect(bar->rect.left(), bar->rect.top(), slider.left() - bar->rect.left(), bar->rect.height());
                case SC_ScrollBarAddPage:
                    return vertical ? QRect(bar->rect.left(), slider.bottom() + 1, bar->rect.width(), bar->rect.bottom() - slider.bottom())
                                    : QRect(slider.right() + 1, bar->rect.top(), bar->rect.right() - slider.right(), bar->rect.height());
                default: break;
                }
            }
        }
        if (control == CC_ComboBox) {
            const QRect r = opt->rect;
            switch (sub) {
            case SC_ComboBoxFrame: return r;
            case SC_ComboBoxArrow: return QRect(r.right() - 29, r.top(), 30, r.height());
            case SC_ComboBoxEditField: return r.adjusted(10, 2, -32, -2);
            case SC_ComboBoxListBoxPopup: return r;
            default: break;
            }
        }
        if (control == CC_SpinBox) {
            const QRect r = opt->rect;
            const auto *spin = qstyleoption_cast<const QStyleOptionSpinBox *>(opt);
            const bool buttons = !spin || spin->buttonSymbols != QAbstractSpinBox::NoButtons;
            switch (sub) {
            case SC_SpinBoxFrame: return r;
            case SC_SpinBoxEditField: return r.adjusted(8, 2, buttons ? -26 : -8, -2);
            case SC_SpinBoxUp: return buttons ? QRect(r.right() - 23, r.top() + 2, 22, r.height() / 2 - 2) : QRect();
            case SC_SpinBoxDown: return buttons ? QRect(r.right() - 23, r.top() + r.height() / 2, 22, r.height() / 2 - 2) : QRect();
            default: break;
            }
        }
        return QProxyStyle::subControlRect(control, opt, sub, widget);
    }

    QRect subElementRect(SubElement element, const QStyleOption *opt, const QWidget *widget = nullptr) const override {
        if (!nativeWidgets && element == SE_LineEditContents && !insideEditor(widget)) {
            const auto *frame = qstyleoption_cast<const QStyleOptionFrame *>(opt);
            if (!frame || frame->lineWidth > 0) return opt->rect.adjusted(9, 1, -9, -1);
        }
        return QProxyStyle::subElementRect(element, opt, widget);
    }

    int styleHint(StyleHint hint, const QStyleOption *opt = nullptr, const QWidget *widget = nullptr, QStyleHintReturn *ret = nullptr) const override {
        if (!nativeWidgets) {
            switch (hint) {
            case SH_DialogButtonBox_ButtonsHaveIcons: return 0;
            case SH_ComboBox_Popup: return 1;
            case SH_Menu_SubMenuPopupDelay: return 150;
            case SH_ScrollBar_LeftClickAbsolutePosition: return 1;
            case SH_ItemView_ShowDecorationSelected: return 1;
            case SH_Slider_AbsoluteSetButtons: return Qt::LeftButton;
            case SH_Slider_PageSetButtons: return Qt::MiddleButton;
            case SH_FocusFrame_AboveWidget: return 0;
            case SH_TabBar_Alignment: return Qt::AlignLeft;
            case SH_Widget_Animation_Duration: return KokageUi::reduceMotion() ? 0 : KokageUi::Tokens::motionMs;
            default: break;
            }
        }
        return QProxyStyle::styleHint(hint, opt, widget, ret);
    }

    // ------------------------------------------------------------ taskbar
    // Panel buttons are painted here (the panel style sheet leaves them alone):
    // app icons at the panel icon size with a running/active indicator, tray
    // icons at 20/28 of it so both read as one family on the 48 px bar.
    enum PanelKind { NotPanel, PanelApp, PanelTray };
    static PanelKind panelKind(const QWidget *w) {
        if (!w || !w->window() || !w->window()->objectName().startsWith(QLatin1String("LXQtPanel"))) return NotPanel;
        if (KokageTaskbar::isLauncher(w) || KokageTaskbar::isTaskButton(w)) return PanelApp;
        for (const QWidget *parent = w; parent && parent != w->window(); parent = parent->parentWidget()) {
            const auto name = parent->objectName();
            if (name == QLatin1String("FancyMenu") || name == QLatin1String("MainMenu")) return PanelApp;
        }
        return PanelTray;
    }
    // Text top bar (Kokage 1.0.4): open windows are words, the current one in the
    // main ink with an accent underline, the rest in the secondary ink. The start
    // button is the brand mark plus "코카게". No pill, only a soft hover.
    // Text top bar (1.0.4): the taskbar in panel.conf uses buttonStyle=Text.
    static bool textBar() { return wordWidth() > 0; }
    // Every word on the text bar gets the same cell (the taskbar's buttonWidth), so
    // pinned words and window names sit on one even rhythm; 0 = not a text bar.
    static int wordWidth() {
        static const int width = [] {
            QSettings panel(QStandardPaths::writableLocation(QStandardPaths::ConfigLocation) + QStringLiteral("/lxqt/panel.conf"),
                            QSettings::IniFormat);
            if (panel.value(QStringLiteral("taskbar/buttonStyle")).toString() != QLatin1String("Text")) return 0;
            return panel.value(QStringLiteral("taskbar/buttonWidth"), 76).toInt();
        }();
        return width;
    }
    // The app, not the long window title ("Firefox", not "… — Mozilla Firefox").
    static QString panelLabel(const QStyleOptionToolButton *tb, const QWidget *widget) {
        if (KokageTaskbar::isLauncher(widget)) {
            // Launcher: the short name of its .desktop file ("파일", "터미널", "브라우저").
            if (const auto *button = qobject_cast<const QToolButton *>(widget); button && button->defaultAction()) {
                const QString id = QFileInfo(button->defaultAction()->data().toString()).completeBaseName();
                const QString name = KokageTaskbar::appName(id);
                if (!name.isEmpty()) return name;
                return button->defaultAction()->text();
            }
        }
        if (KokageTaskbar::isTaskButton(widget))
            for (const QWidget *w = widget; w; w = w->parentWidget())
                if (KokageTaskbar::isTaskGroup(w)) {
                    const QString name = KokageTaskbar::appName(w->objectName());
                    return name.isEmpty() ? tb->text : name;
                }
        return tb->text;
    }
    bool drawPanelTextButton(const QStyleOptionToolButton *tb, QPainter *p, const QWidget *widget) const {
        const auto &c = tone(tb);
        const unsigned state = stateOf(tb);
        const bool task = KokageTaskbar::isTaskButton(widget);
        const bool active = task && (tb->state & State_On);
        const QRectF cell = QRectF(tb->rect).adjusted(2, 4, -2, -4);
        p->save();
        p->setRenderHint(QPainter::Antialiasing);
        p->setPen(Qt::NoPen);
        if (state & KokageUi::Paint::Pressed) p->setBrush(rgb(c.selection));
        else if (active) p->setBrush(rgb((state & KokageUi::Paint::Hover) ? c.selection : c.rowHover));
        else if (state & KokageUi::Paint::Hover) p->setBrush(rgb(c.rowHover));
        else p->setBrush(Qt::NoBrush);
        p->drawRoundedRect(cell, KokageUi::Tokens::radiusMenuItem, KokageUi::Tokens::radiusMenuItem);
        QFont font = widget ? widget->font() : p->font();
        const bool launcher = KokageTaskbar::isLauncher(widget);
        // Status text on the tray side (battery "78% · 7.9W · 6시간 2분"): regular weight like
        // the clock beside it, centred in its button (it sat flush left, 2026-12-09).
        const bool tray = panelKind(widget) == PanelTray;
        // Only the current window (and the brand) is emphasised; pinned words and
        // other windows share the quiet secondary ink.
        if (active || (!task && !launcher && !tray)) font.setWeight(QFont::DemiBold);
        p->setFont(font);
        const QFontMetricsF fm(font);
        qreal x = cell.left() + 8;
        // In the text bar, pinned and running apps are words at every width.
        // Icon-only dock buttons take the separate drawPanelButton path.
        const bool icon = !task && !launcher && tb->toolButtonStyle != Qt::ToolButtonTextOnly && !tb->icon.isNull();
        if (icon) {
            const int side = qBound(14, qRound(fm.height() * 1.05),18);
            const qreal ratio = widget ? widget->devicePixelRatioF() : p->device()->devicePixelRatioF();
            const QPixmap pm = tb->icon.pixmap(QSize(side, side), ratio);
            p->drawPixmap(QRectF(x, cell.center().y() - side / 2.0, side, side), pm, QRectF(pm.rect()));
            x += side + 8;
        }
        const bool centred = !icon && (task || tray || launcher);
        const QRectF textRect = centred ? cell.adjusted(7, 0, -7, 0)
                                        : QRectF(x, cell.top(), cell.right() - 6 - x, cell.height());
        const QString text = panelLabel(tb, widget);
        const QString label = fm.elidedText(text, Qt::ElideRight, textRect.width());
        p->setPen(rgb(active || !task ? c.text : c.textSub));
        p->drawText(textRect, Qt::AlignVCenter | (centred ? Qt::AlignHCenter : Qt::AlignLeft), label);
        if (active) {
            const qreal w = qMin(fm.horizontalAdvance(label), textRect.width());
            const qreal left = centred ? textRect.center().x() - w / 2 : x;
            p->setPen(Qt::NoPen);
            p->setBrush(rgb(c.accentDeco));
            p->drawRoundedRect(QRectF(left, cell.bottom() - 2, w, 2), 1, 1);
        }
        p->restore();
        if (state & KokageUi::Paint::Focus) KokageUi::Paint::focusRing(*p, cell.toRect(), KokageUi::Tokens::radiusMenuItem, c);
        return true;
    }

    bool drawPanelButton(const QStyleOptionComplex *opt, QPainter *p, const QWidget *widget) const {
        const auto *tb = qstyleoption_cast<const QStyleOptionToolButton *>(opt);
        const PanelKind kind = panelKind(widget);
        if (!tb || kind == NotPanel) return false;
        if ((tb->toolButtonStyle != Qt::ToolButtonIconOnly && !tb->text.isEmpty())
            || (textBar() && KokageTaskbar::isLauncher(widget)))
            return drawPanelTextButton(tb, p, widget);
        if (tb->icon.isNull()) return false;
        const auto &c = tone(opt);
        const unsigned state = stateOf(opt);
        const bool launcher = KokageTaskbar::isLauncher(widget);
        const bool task = KokageTaskbar::isTaskButton(widget);
        // A pinned launcher is hidden while its application runs (taskbar.h);
        // task buttons carry the running dot and, when active, the accent bar.
        const bool running = task;
        const bool active = task && (opt->state & State_On);
        const QRectF cell = QRectF(opt->rect).adjusted(2, 4, -2, -4);
        p->save();
        p->setRenderHint(QPainter::Antialiasing);
        p->setPen(Qt::NoPen);
        if (state & KokageUi::Paint::Pressed) p->setBrush(rgb(c.selection));
        else if (active) p->setBrush(rgb((state & KokageUi::Paint::Hover) ? c.selection : c.rowHover));
        else if (state & KokageUi::Paint::Hover) p->setBrush(rgb(c.rowHover));
        else p->setBrush(Qt::NoBrush);
        p->drawRoundedRect(cell, KokageUi::Tokens::radiusMenuItem, KokageUi::Tokens::radiusMenuItem);
        const int budget = qMax(16, qMin(kind==PanelApp && cell.height()>=44 ? 32 : tb->iconSize.height(), int(cell.height()) - 8));
        // The start mark is drawn at the full app-icon size (24/28 looked undersized on the laptop).
        const bool start = widget->objectName() == QLatin1String("FancyMenu") || widget->objectName() == QLatin1String("MainMenu");
        const int side = kind == PanelApp ? budget : qMax(16, qRound(budget * 20.0 / 28.0));
        const QIcon::Mode mode = (opt->state & State_Enabled) ? QIcon::Normal : QIcon::Disabled;
        const qreal ratio = widget ? widget->devicePixelRatioF() : p->device()->devicePixelRatioF();
        const QPixmap pixmap = tb->icon.pixmap(QSize(side, side), ratio, mode, (opt->state & State_On) ? QIcon::On : QIcon::Off);
        const QPointF at(cell.center().x() - side / 2.0, cell.center().y() - side / 2.0 - (running ? 1 : 0));
        p->drawPixmap(QRectF(at, QSizeF(side, side)), pixmap, QRectF(pixmap.rect()));
        if (running) {
            const qreal width = active ? 20 : 5;
            p->setBrush(rgb(active ? c.accentDeco : c.textSub));
            p->drawRoundedRect(QRectF(cell.center().x() - width / 2, cell.bottom() - 3, width, 3), 1.5, 1.5);
        }
        p->restore();
        if (state & KokageUi::Paint::Focus) KokageUi::Paint::focusRing(*p, cell.toRect(), KokageUi::Tokens::radiusMenuItem, c);
        return true;
    }

    void drawComplexControl(ComplexControl control, const QStyleOptionComplex *opt, QPainter *p, const QWidget *widget = nullptr) const override {
        if (nativeWidgets) return QProxyStyle::drawComplexControl(control, opt, p, widget);
        if (control == CC_ToolButton && drawPanelButton(opt, p, widget)) return;
        const auto &c = tone(opt);
        // PCManFM keeps themed action icons from the previous palette. Tint
        // only toolbar glyphs at paint time. Leave actions, shortcuts, state,
        // layout, user file icons and vendor application logos untouched.
        if (control == CC_ToolButton && widget && widget->window()->property("kokageFilesWindow").toBool()) {
            const auto *tb = qstyleoption_cast<const QStyleOptionToolButton *>(opt);
            const QWidget *bar = widget->parentWidget();
            while (bar && !qobject_cast<const QToolBar *>(bar)) bar = bar->parentWidget();
            if (bar && tb && !tb->icon.isNull() && tb->iconSize.isValid() && !tb->iconSize.isEmpty()) {
                const auto state = (tb->state & State_On) ? QIcon::On : QIcon::Off;
                QPixmap glyph = tb->icon.pixmap(tb->iconSize, widget->devicePixelRatioF(), QIcon::Normal, state);
                if (!glyph.isNull() && glyph.hasAlphaChannel()) {
                    QPainter mask(&glyph);
                    mask.setCompositionMode(QPainter::CompositionMode_SourceIn);
                    mask.fillRect(glyph.rect(), rgb(tb->state & State_Enabled ? c.text : c.disabled));
                    mask.end();
                    QStyleOptionToolButton copy = *tb;
                    copy.icon = QIcon(glyph);
                    copy.icon.addPixmap(glyph, QIcon::Active, state);
                    copy.icon.addPixmap(glyph, QIcon::Disabled, state);
                    return QProxyStyle::drawComplexControl(control, &copy, p, widget);
                }
            }
        }
        switch (control) {
        case CC_ScrollBar:
            if (const auto *bar = qstyleoption_cast<const QStyleOptionSlider *>(opt)) {
                unsigned state = stateOf(opt) & ~KokageUi::Paint::Pressed;
                if ((bar->activeSubControls & SC_ScrollBarSlider) && (bar->state & State_Sunken)) state |= KokageUi::Paint::Pressed;
                if (bar->maximum == bar->minimum) return;
                KokageUi::Paint::scrollBar(*p, bar->rect, scrollSlider(bar), bar->orientation, state, c);
            }
            return;
        case CC_Slider:
            if (const auto *slider = qstyleoption_cast<const QStyleOptionSlider *>(opt)) {
                const double span = slider->maximum - slider->minimum;
                double ratio = span > 0 ? (slider->sliderPosition - slider->minimum) / span : 0;
                if (slider->upsideDown) ratio = 1 - ratio;
                unsigned state = stateOf(opt);
                if (!(slider->activeSubControls & SC_SliderHandle)) state &= ~KokageUi::Paint::Pressed;
                KokageUi::Paint::slider(*p, slider->rect, ratio, slider->orientation, state, c);
            }
            return;
        case CC_ComboBox:
            if (const auto *combo = qstyleoption_cast<const QStyleOptionComboBox *>(opt)) {
                unsigned state = stateOf(opt);
                if (combo->editable) KokageUi::Paint::field(*p, combo->rect, state, c);
                else {
                    const bool open = combo->state & State_On;
                    QColor fill = rgb((state & KokageUi::Paint::Disabled) ? c.surfaceSunken : (state & KokageUi::Paint::Hover) ? c.controlHover : c.controlBg);
                    QColor border = rgb((state & KokageUi::Paint::Disabled) ? c.line : open ? c.focus : c.strokeStrong);
                    p->save();
                    p->setRenderHint(QPainter::Antialiasing);
                    p->setPen(QPen(border, 1));
                    p->setBrush(fill);
                    p->drawRoundedRect(QRectF(combo->rect).adjusted(.5, .5, -.5, -.5), 7.5, 7.5);
                    p->restore();
                    if (state & KokageUi::Paint::Focus) KokageUi::Paint::focusRing(*p, combo->rect, KokageUi::Tokens::radiusControl, c);
                }
                const QRect arrow = subControlRect(CC_ComboBox, opt, SC_ComboBoxArrow, widget);
                KokageUi::paintIcon(*p, combo->state & State_On ? QStringLiteral("chevron-up") : QStringLiteral("chevron-down"),
                                    QRectF(arrow.center().x() - 8 + 1, arrow.center().y() - 8 + 1, 16, 16),
                                    rgb((combo->state & State_Enabled) ? c.textSub : c.disabled));
            }
            return;
        case CC_SpinBox:
            if (const auto *spin = qstyleoption_cast<const QStyleOptionSpinBox *>(opt)) {
                if (spin->frame) KokageUi::Paint::field(*p, spin->rect, stateOf(opt) & ~KokageUi::Paint::Pressed, c);
                for (const auto &part : {std::pair{SC_SpinBoxUp, QStringLiteral("chevron-up")}, std::pair{SC_SpinBoxDown, QStringLiteral("chevron-down")}}) {
                    const QRect box = subControlRect(CC_SpinBox, opt, part.first, widget);
                    if (box.isEmpty()) continue;
                    const bool enabled = (spin->state & State_Enabled) && (spin->stepEnabled & (part.first == SC_SpinBoxUp ? QAbstractSpinBox::StepUpEnabled : QAbstractSpinBox::StepDownEnabled));
                    if (enabled && (spin->activeSubControls & part.first) && (spin->state & (State_MouseOver | State_Sunken))) {
                        p->save();
                        p->setRenderHint(QPainter::Antialiasing);
                        p->setPen(Qt::NoPen);
                        p->setBrush(rgb((spin->state & State_Sunken) ? c.controlPressed : c.controlHover));
                        p->drawRoundedRect(QRectF(box).adjusted(1, 1, -1, -1), 4, 4);
                        p->restore();
                    }
                    KokageUi::paintIcon(*p, part.second, QRectF(box.center().x() - 6 + 1, box.center().y() - 6 + 1, 12, 12), rgb(enabled ? c.textSub : c.disabled), 2.2);
                }
            }
            return;
        default:
            break;
        }
        QProxyStyle::drawComplexControl(control, opt, p, widget);
    }

    void drawControl(ControlElement element, const QStyleOption *opt, QPainter *p, const QWidget *widget = nullptr) const override {
        if (nativeWidgets) return QProxyStyle::drawControl(element, opt, p, widget);
        const auto &c = tone(opt);
        switch (element) {
        case CE_PushButtonLabel:
            if (const auto *button = qstyleoption_cast<const QStyleOptionButton *>(opt)) {
                QStyleOptionButton copy = *button;
                const bool primary = (button->features & QStyleOptionButton::DefaultButton) && !(button->features & QStyleOptionButton::Flat);
                const bool enabled = button->state & State_Enabled;
                copy.palette.setColor(QPalette::ButtonText, rgb(!enabled ? c.disabled : primary ? c.onAccent : c.text));
                copy.state &= ~(State_Sunken | State_On);
                return QProxyStyle::drawControl(element, &copy, p, widget);
            }
            break;
        case CE_ProgressBarGroove:
            return;
        case CE_ProgressBarContents:
            if (const auto *bar = qstyleoption_cast<const QStyleOptionProgressBar *>(opt)) {
                QRectF groove = bar->rect;
                if (bar->textVisible && !bar->text.isEmpty()) groove.setRight(groove.right() - bar->fontMetrics.horizontalAdvance(QStringLiteral("100%")) - 10);
                const qint64 span = qint64(bar->maximum) - bar->minimum;
                double ratio = span > 0 ? double(bar->progress - bar->minimum) / span : -1;
                double phase = 0.35;
                if (ratio < 0 && widget) phase = ((QDateTime::currentMSecsSinceEpoch() / 40) % 65) / 50.0 - 0.3;
                if (bar->invertedAppearance && ratio >= 0) ratio = 1 - ratio;
                KokageUi::Paint::progress(*p, groove, ratio, phase, bar->state & State_Horizontal ? Qt::Horizontal : Qt::Vertical, c, 0);
                if (ratio < 0 && widget && !KokageUi::reduceMotion())
                    QTimer::singleShot(40, const_cast<QWidget *>(widget), qOverload<>(&QWidget::update));
            }
            return;
        case CE_ProgressBarLabel:
            if (const auto *bar = qstyleoption_cast<const QStyleOptionProgressBar *>(opt)) {
                if (!bar->textVisible || bar->text.isEmpty()) return;
                p->setPen(rgb(c.textSub));
                p->drawText(bar->rect, Qt::AlignVCenter | Qt::AlignRight, bar->text);
            }
            return;
        case CE_TabBarTabShape:
            if (const auto *tab = qstyleoption_cast<const QStyleOptionTab *>(opt)) {
                const bool selected = tab->state & State_Selected;
                const bool hover = (tab->state & State_MouseOver) && (tab->state & State_Enabled);
                const QRectF r = tab->rect;
                p->save();
                p->setRenderHint(QPainter::Antialiasing);
                if (hover && !selected) {
                    p->setPen(Qt::NoPen);
                    p->setBrush(rgb(c.rowHover));
                    p->drawRoundedRect(r.adjusted(2, 3, -2, -2), 6, 6);
                }
                if (selected) {
                    p->setPen(Qt::NoPen);
                    p->setBrush(rgb(c.selection));
                    p->drawRoundedRect(r.adjusted(3,5,-3,-5),9,9);
                    p->setBrush(rgb(c.accentDeco));
                    switch (tab->shape) {
                    case QTabBar::RoundedSouth: case QTabBar::TriangularSouth: p->drawRoundedRect(QRectF(r.left() + 8, r.top(), r.width() - 16, 2), 1, 1); break;
                    case QTabBar::RoundedWest: case QTabBar::TriangularWest: p->drawRoundedRect(QRectF(r.right() - 1, r.top() + 8, 2, r.height() - 16), 1, 1); break;
                    case QTabBar::RoundedEast: case QTabBar::TriangularEast: p->drawRoundedRect(QRectF(r.left(), r.top() + 8, 2, r.height() - 16), 1, 1); break;
                    default: p->drawRoundedRect(QRectF(r.left() + 8, r.bottom() - 1, r.width() - 16, 2), 1, 1);
                    }
                }
                p->restore();
                if ((tab->state & State_HasFocus) && (tab->state & State_KeyboardFocusChange))
                    KokageUi::Paint::focusRing(*p, r.adjusted(2, 3, -2, -3), 6, c);
            }
            return;
        case CE_TabBarTabLabel:
            if (const auto *tab = qstyleoption_cast<const QStyleOptionTab *>(opt)) {
                QStyleOptionTab copy = *tab;
                const bool active = tab->state & (State_Selected | State_MouseOver);
                copy.palette.setColor(QPalette::WindowText, rgb(!(tab->state & State_Enabled) ? c.disabled : active ? c.text : c.textSub));
                copy.palette.setColor(QPalette::ButtonText, copy.palette.color(QPalette::WindowText));
                return QProxyStyle::drawControl(element, &copy, p, widget);
            }
            break;
        case CE_MenuItem:
            if (const auto *item = qstyleoption_cast<const QStyleOptionMenuItem *>(opt)) {
                if (item->menuItemType == QStyleOptionMenuItem::Separator) {
                    const int y = item->rect.center().y();
                    p->fillRect(QRect(item->rect.left() + 10, y, item->rect.width() - 20, 1), rgb(c.line));
                    if (!item->text.isEmpty()) {
                        p->setPen(rgb(c.textSub));
                        p->drawText(item->rect.adjusted(12, 0, -12, 0), Qt::AlignVCenter | Qt::AlignLeft, item->text);
                    }
                    return;
                }
                QStyleOptionMenuItem copy = *item;
                const bool selected = (item->state & State_Selected) && (item->state & State_Enabled);
                if (selected) KokageUi::Paint::row(*p, QRectF(item->rect).adjusted(4, 0, -4, 0), true, false, true, c);
                copy.state &= ~State_Selected;
                const QColor ink = rgb((item->state & State_Enabled) ? c.text : c.disabled);
                for (auto role : {QPalette::Text, QPalette::WindowText, QPalette::ButtonText}) copy.palette.setColor(role, ink);
                return QProxyStyle::drawControl(element, &copy, p, widget);
            }
            break;
        case CE_MenuBarItem:
            if (const auto *item = qstyleoption_cast<const QStyleOptionMenuItem *>(opt)) {
                QStyleOptionMenuItem copy = *item;
                if ((item->state & (State_Selected | State_Sunken)) && (item->state & State_Enabled))
                    KokageUi::Paint::row(*p, QRectF(item->rect).adjusted(2, 3, -2, -3), false, true, true, c);
                copy.state &= ~(State_Selected | State_Sunken);
                copy.palette.setColor(QPalette::ButtonText, rgb(c.text));
                return QProxyStyle::drawControl(element, &copy, p, widget);
            }
            break;
        case CE_MenuBarEmptyArea:
            p->fillRect(opt->rect, opt->palette.window());
            return;
        case CE_ToolBar:
            p->fillRect(opt->rect, rgb(widget && widget->objectName()=="kokageFolderTools" ? c.surface : c.bar));
            if (opt->state & State_Horizontal)
                p->fillRect(QRect(opt->rect.left(), opt->rect.bottom(), opt->rect.width(), 1), rgb(c.line));
            return;
        case CE_HeaderSection: {
            const bool hover = (opt->state & State_MouseOver) && (opt->state & State_Enabled);
            p->fillRect(opt->rect, hover ? rgb(c.rowHover) : rgb(c.surfaceSunken));
            p->fillRect(QRect(opt->rect.left(), opt->rect.bottom(), opt->rect.width(), 1), rgb(c.border));
            // Preserve the native resize hit target; only the painted divider is quieter.
            if (hover) p->fillRect(QRect(opt->rect.right(), opt->rect.top() + 6, 1, qMax(0, opt->rect.height() - 12)), rgb(c.border));
            return;
        }
        case CE_HeaderEmptyArea:
            p->fillRect(opt->rect, rgb(c.surfaceSunken));
            p->fillRect(QRect(opt->rect.left(), opt->rect.bottom(), opt->rect.width(), 1), rgb(c.line));
            return;
        case CE_HeaderLabel:
            if (const auto *header = qstyleoption_cast<const QStyleOptionHeader *>(opt)) {
                QStyleOptionHeader copy = *header;
                copy.palette.setColor(QPalette::ButtonText, rgb(c.textSub));
                return QProxyStyle::drawControl(element, &copy, p, widget);
            }
            break;
        case CE_ItemViewItem:
            if (const auto *item = qstyleoption_cast<const QStyleOptionViewItem *>(opt)) {
                QStyleOptionViewItem copy = *item;
                if (widget && widget->inherits("Fm::FolderViewTreeView")) {
                    copy.rect.adjust(7,0,-4,0);
                    if (item->index.column()>0 && !(item->state & State_Selected))
                        copy.palette.setColor(QPalette::Text,rgb(c.textSub));
                } else if (widget && widget->inherits("Fm::PlacesView")) {
                    copy.rect.adjust(6,0,-3,0);
                    if (item->state & State_Selected) copy.font.setWeight(QFont::DemiBold);
                }
                readableSelection(copy);
                return QProxyStyle::drawControl(element, &copy, p, widget);
            }
            break;
        case CE_Splitter:
            if (opt->state & State_MouseOver) p->fillRect(opt->rect, rgb(c.line));
            return;
        case CE_ShapedFrame:
            if (const auto *frame = qstyleoption_cast<const QStyleOptionFrame *>(opt)) {
                if (frame->frameShape == QFrame::HLine || frame->frameShape == QFrame::VLine) {
                    const QRect r = frame->rect;
                    p->fillRect(frame->frameShape == QFrame::HLine ? QRect(r.left(), r.center().y(), r.width(), 1) : QRect(r.center().x(), r.top(), 1, r.height()), rgb(c.line));
                    return;
                }
            }
            break;
        case CE_FocusFrame:
            return;
        default:
            break;
        }
        QProxyStyle::drawControl(element, opt, p, widget);
    }

    void drawKokagePrimitive(PrimitiveElement pe, const QStyleOption *opt, QPainter *p, const QWidget *widget) const {
        const auto &c = tone(opt);
        const unsigned state = stateOf(opt);
        switch (pe) {
        case PE_PanelButtonCommand:
        case PE_PanelButtonBevel: {
            using KokageUi::Paint::Fill;
            Fill fill = Fill::Secondary;
            if (const auto *button = qstyleoption_cast<const QStyleOptionButton *>(opt)) {
                if (button->features & QStyleOptionButton::Flat) fill = Fill::Subtle;
                else if (button->features & QStyleOptionButton::DefaultButton) fill = Fill::Primary;
            }
            KokageUi::Paint::control(*p, opt->rect, fill, state, c);
            return;
        }
        case PE_FrameDefaultButton:
        case PE_FrameButtonTool:
        case PE_FrameFocusRect:
        case PE_FrameLineEdit:
        case PE_FrameStatusBarItem:
        case PE_FrameMenu:
            return;
        case PE_PanelButtonTool: {
            if (widget && widget->inherits("Fm::PathButton") && !(state & KokageUi::Paint::Focus)) {
                p->save();
                p->setRenderHint(QPainter::Antialiasing);
                p->setPen(Qt::NoPen);
                if (opt->state & (State_On|State_MouseOver|State_Sunken)) {
                    p->setBrush(rgb(opt->state & State_On ? c.selection : c.rowHover));
                    p->drawRoundedRect(QRectF(opt->rect).adjusted(1,0,-1,0),8,8);
                } else {
                    const auto r=opt->rect;
                    p->setPen(QPen(rgb(c.strokeStrong),1.25));
                    const QPointF m(r.right()-3,r.center().y());
                    p->drawLine(m-QPointF(2.5,3),m);p->drawLine(m,m+QPointF(-2.5,3));
                }
                p->restore();
                return;
            }
            if ((opt->state & State_AutoRaise) && !(state & (KokageUi::Paint::Hover | KokageUi::Paint::Pressed | KokageUi::Paint::Checked))) {
                if (state & KokageUi::Paint::Focus) KokageUi::Paint::focusRing(*p, opt->rect, KokageUi::Tokens::radiusControl, c);
                return;
            }
            if (state & KokageUi::Paint::Checked && !(state & KokageUi::Paint::Pressed)) {
                p->save();
                p->setRenderHint(QPainter::Antialiasing);
                p->setPen(Qt::NoPen);
                p->setBrush(rgb(c.selection));
                p->drawRoundedRect(QRectF(opt->rect), KokageUi::Tokens::radiusControl, KokageUi::Tokens::radiusControl);
                p->restore();
                if (state & KokageUi::Paint::Focus) KokageUi::Paint::focusRing(*p, opt->rect, KokageUi::Tokens::radiusControl, c);
                return;
            }
            KokageUi::Paint::control(*p, opt->rect, (opt->state & State_AutoRaise) ? KokageUi::Paint::Fill::Subtle : KokageUi::Paint::Fill::Secondary,
                                     state & ~KokageUi::Paint::Checked, c);
            return;
        }
        case PE_PanelLineEdit:
            if (insideEditor(widget)) return;
            if (const auto *frame = qstyleoption_cast<const QStyleOptionFrame *>(opt); frame && frame->lineWidth <= 0) {
                p->fillRect(opt->rect, opt->palette.base());
                return;
            }
            KokageUi::Paint::field(*p, opt->rect, state & ~KokageUi::Paint::Pressed, c);
            return;
        case PE_IndicatorCheckBox:
        case PE_IndicatorItemViewItemCheck: {
            const int side = qMin(18, qMin(opt->rect.width(), opt->rect.height()));
            const QRectF box(opt->rect.x() + (opt->rect.width() - side) / 2.0, opt->rect.y() + (opt->rect.height() - side) / 2.0, side, side);
            const Qt::CheckState check = (opt->state & State_NoChange) ? Qt::PartiallyChecked : (opt->state & State_On) ? Qt::Checked : Qt::Unchecked;
            KokageUi::Paint::checkBox(*p, box, check, state & ~(KokageUi::Paint::Pressed | KokageUi::Paint::Checked), c);
            return;
        }
        case PE_IndicatorRadioButton: {
            const int side = qMin(18, qMin(opt->rect.width(), opt->rect.height()));
            const QRectF box(opt->rect.x() + (opt->rect.width() - side) / 2.0, opt->rect.y() + (opt->rect.height() - side) / 2.0, side, side);
            KokageUi::Paint::radio(*p, box, opt->state & State_On, state & ~KokageUi::Paint::Pressed, c);
            return;
        }
        case PE_PanelMenu:
        case PE_FrameWindow:
            if (pe == PE_PanelMenu || qobject_cast<const QMenu *>(widget)) {
                KokageUi::Paint::surface(*p, QRectF(opt->rect), c, KokageUi::Tokens::radiusControl, true);
                return;
            }
            break;
        case PE_PanelTipLabel:
            KokageUi::Paint::tooltip(*p, opt->rect, c);
            return;
        case PE_FrameGroupBox:
            KokageUi::Paint::surface(*p, QRectF(opt->rect), c, KokageUi::Tokens::radiusCard);
            return;
        case PE_FrameTabWidget:
            KokageUi::Paint::surface(*p, QRectF(opt->rect), c, KokageUi::Tokens::radiusControl);
            return;
        case PE_FrameTabBarBase:
            if (const auto *base = qstyleoption_cast<const QStyleOptionTabBarBase *>(opt))
                p->fillRect(QRect(base->rect.left(), base->rect.bottom(), base->rect.width(), 1), rgb(c.line));
            return;
        case PE_Frame:
            p->save();
            p->setRenderHint(QPainter::Antialiasing);
            p->setPen(QPen(rgb(c.border), 1));
            p->setBrush(Qt::NoBrush);
            p->drawRoundedRect(QRectF(opt->rect).adjusted(.5, .5, -.5, -.5), 6, 6);
            p->restore();
            return;
        case PE_PanelItemViewItem:
        case PE_PanelItemViewRow: {
            const bool selected = opt->state & State_Selected;
            const bool hover = (opt->state & State_MouseOver) && (opt->state & State_Enabled);
            if (widget && widget->inherits("Fm::PlacesView")) {
                if (pe==PE_PanelItemViewRow && (selected || hover))
                    KokageUi::Paint::row(*p,QRectF(opt->rect).adjusted(1,2,-1,-2),selected,hover,true,c);
                return;
            }
            if (pe == PE_PanelItemViewRow) {
                if (const auto *item = qstyleoption_cast<const QStyleOptionViewItem *>(opt); item && (item->features & QStyleOptionViewItem::Alternate) && !selected)
                    p->fillRect(opt->rect, rgb(c.surfaceSunken));
            }
            if (!selected && !hover) return;
            const bool list = qobject_cast<const QListView *>(widget) && !qobject_cast<const QTreeView *>(widget);
            const bool active = opt->state & State_Active;
            if (list) KokageUi::Paint::row(*p, QRectF(opt->rect).adjusted(2, 1, -2, -1), selected, hover, active, c);
            else p->fillRect(opt->rect, rgb(selected ? (active ? c.selection : c.rowHover) : c.rowHover));
            return;
        }
        case PE_IndicatorArrowDown:
        case PE_IndicatorArrowUp:
        case PE_IndicatorArrowLeft:
        case PE_IndicatorArrowRight: {
            const QString name = pe == PE_IndicatorArrowDown ? QStringLiteral("chevron-down") : pe == PE_IndicatorArrowUp ? QStringLiteral("chevron-up")
                               : pe == PE_IndicatorArrowLeft ? QStringLiteral("chevron-left") : QStringLiteral("chevron-right");
            const double side = qMin<double>(16, qMin(opt->rect.width(), opt->rect.height()));
            KokageUi::paintIcon(*p, name, QRectF(opt->rect.center().x() - side / 2 + .5, opt->rect.center().y() - side / 2 + .5, side, side),
                                rgb((opt->state & State_Enabled) ? c.textSub : c.disabled), 2.2);
            return;
        }
        case PE_IndicatorBranch:
            if (opt->state & State_Children) {
                const double side = 14;
                KokageUi::paintIcon(*p, (opt->state & State_Open) ? QStringLiteral("chevron-down") : QStringLiteral("chevron-right"),
                                    QRectF(opt->rect.center().x() - side / 2 + .5, opt->rect.center().y() - side / 2 + .5, side, side), rgb(c.textSub), 2.2);
            }
            return;
        case PE_IndicatorHeaderArrow:
            if (const auto *header = qstyleoption_cast<const QStyleOptionHeader *>(opt)) {
                const QString name = header->sortIndicator == QStyleOptionHeader::SortUp ? QStringLiteral("chevron-up") : QStringLiteral("chevron-down");
                KokageUi::paintIcon(*p, name, QRectF(opt->rect.center().x() - 6, opt->rect.center().y() - 6, 12, 12), rgb(c.textSub), 2.2);
            }
            return;
        case PE_IndicatorToolBarSeparator: {
            const QRect r = opt->rect;
            if (opt->state & State_Horizontal) p->fillRect(QRect(r.center().x(), r.top() + 6, 1, r.height() - 12), rgb(c.line));
            else p->fillRect(QRect(r.left() + 6, r.center().y(), r.width() - 12, 1), rgb(c.line));
            return;
        }
        case PE_IndicatorToolBarHandle:
            return;
        case PE_PanelScrollAreaCorner:
            p->fillRect(opt->rect, opt->palette.window());
            return;
        case PE_IndicatorTabClose: {
            const bool hover = (opt->state & State_MouseOver) && (opt->state & State_Enabled);
            if (hover) {
                p->save();
                p->setRenderHint(QPainter::Antialiasing);
                p->setPen(Qt::NoPen);
                p->setBrush(rgb(c.controlHover));
                p->drawRoundedRect(QRectF(opt->rect), 4, 4);
                p->restore();
            }
            KokageUi::paintIcon(*p, QStringLiteral("close"), QRectF(opt->rect.center().x() - 6 + .5, opt->rect.center().y() - 6 + .5, 12, 12),
                                rgb(hover ? c.text : c.textSub), 2.2);
            return;
        }
        default:
            break;
        }
        QProxyStyle::drawPrimitive(pe, opt, p, widget);
    }
};
class KokagePlugin final : public QStylePlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.qt-project.Qt.QStyleFactoryInterface" FILE "kokage.json")
public:
    QStyle *create(const QString &key) override {
        return key.compare("Kokage",Qt::CaseInsensitive)==0 ? new KokageStyle : nullptr;
    }
};
#include "kokage.moc"
