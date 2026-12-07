// Original Kokage Qt 6 adapter. Fusion retains accessibility and control semantics.
#include <QApplication>
#include <QStylePlugin>
#include <QStyleFactory>
#include <QProxyStyle>
#include <QPainter>
#include <QStyleOption>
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
#include <QMenu>
#include <QProcess>
#include <QAction>
#include <xcb/xcb.h>
#include <cstdlib>
#include <cstring>

// EWMH struts use physical root-window pixels. Qt geometry uses logical units.
static void reserveDock(QWidget *dock) {
    auto *native = qGuiApp->nativeInterface<QNativeInterface::QX11Application>();
    if (!native || QGuiApplication::screens().size() != 1) return;
    auto *connection = native->connection();
    const auto window = static_cast<xcb_window_t>(dock->winId());
    auto *size = xcb_get_geometry_reply(connection, xcb_get_geometry(connection, window), nullptr);
    if (!size) return;
    const auto root = size->root;
    const unsigned width = size->width;
    std::free(size);
    auto *position = xcb_translate_coordinates_reply(connection,
        xcb_translate_coordinates(connection, window, root, 0, 0), nullptr);
    auto *desktop = xcb_get_geometry_reply(connection, xcb_get_geometry(connection, root), nullptr);
    if (position && desktop && position->dst_x >= 0 && position->dst_y >= 0 && position->dst_y < desktop->height) {
        const uint32_t start = position->dst_x;
        const uint32_t strut[12] = {0, 0, 0, uint32_t(desktop->height - position->dst_y),
                                    0, 0, 0, 0, 0, 0, start, start + width - 1};
        for (const auto *name : {"_NET_WM_STRUT_PARTIAL", "_NET_WM_STRUT"}) {
            auto *atom = xcb_intern_atom_reply(connection,
                xcb_intern_atom(connection, false, std::strlen(name), name), nullptr);
            if (atom) {
                xcb_change_property(connection, XCB_PROP_MODE_REPLACE, window, atom->atom,
                    XCB_ATOM_CARDINAL, 32, std::strcmp(name, "_NET_WM_STRUT") == 0 ? 4 : 12, strut);
                std::free(atom);
            }
        }
        xcb_flush(connection);
    }
    std::free(position);
    std::free(desktop);
}


static QStyle *kokageBaseStyle() {
    QStyle *style=QStyleFactory::create(qEnvironmentVariable("KOKAGE_STYLE_BASE")=="Breeze"?"Breeze":"Fusion");
    return style?style:QStyleFactory::create("Fusion");
}
class KokageStyle final : public QProxyStyle {
    int radius = 6;
    int controlHeight = 30;
    QJsonObject palettes;
    bool nativeWidgets=qEnvironmentVariable("KOKAGE_STYLE_BASE")=="Breeze";
public:
    KokageStyle() : QProxyStyle(kokageBaseStyle()) {
        setObjectName("Kokage");
        QFile file("/usr/share/kokage/azure/design-tokens.json");
        if (file.open(QIODevice::ReadOnly)) {
            const auto root = QJsonDocument::fromJson(file.readAll()).object();
            palettes = root.value("palettes").toObject();
            radius = qBound(0, root.value("radius").toObject().value("control").toInt(6), 12);
            controlHeight = qBound(24, root.value("control").toObject().value("min_height").toInt(30), 40);
        }
    }
    // X Shape clipping avoids black ARGB corners without a compositor.
    void clipPanel(QWidget *w) {
        QPainterPath path;
        path.addRoundedRect(QRectF(w->rect()),12,12);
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
        if(auto *root=window->findChild<QAction *>("actionOpenAsRoot"))root->setVisible(false);
        // Native actions/shortcuts survive; file operations stay in libfm-qt.
        for(const auto &name:{"actionThumbnailView","actionCompactView","actionNewTab"})
            if(auto *a=window->findChild<QAction *>(name))bar->removeAction(a);
        auto *computer=new QAction(QIcon::fromTheme("computer"),QStringLiteral("내 컴퓨터 · 저장장치"),bar);
        computer->setObjectName("kokageStorageOverview");
        connect(computer,&QAction::triggered,bar,[]{QProcess::startDetached("kokage-control",{"--page","storage"});});
        bar->insertAction(go,computer);bar->setIconSize(QSize(20,20));
        bar->setContentsMargins(6,6,6,6);
        for(auto *a:bar->actions()) {
            if(a->objectName()=="actionGo")bar->removeAction(a);
        }
        // Scoped spacing only. All file views, shortcuts and I/O stay native.
        window->setStyleSheet(window->styleSheet()+QStringLiteral(
            "QToolBar { spacing:4px; padding:4px; } QToolBar QToolButton { padding:5px; }"
            "QTabBar::tab { padding:7px 12px; } QTreeView { padding:4px; }"));
        if(!window->isMaximized() && !window->isFullScreen() && window->screen()) {
            const auto room=window->screen()->availableGeometry().adjusted(12,12,-12,-12);
            const int frame=qMax(36,window->frameGeometry().height()-window->height());
            window->resize(qMin(window->width(),room.width()),qMin(window->height(),qMax(240,room.height()-frame)));
        }
    }
    bool eventFilter(QObject *object,QEvent *event) override {
        auto *w=qobject_cast<QWidget *>(object);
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
                // Anchor the actual popup to the actual dock, in Qt logical coordinates.
                QWidget *dock=nullptr;
                for (auto *top:QApplication::topLevelWidgets())
                    if (top->objectName()=="LXQtPanel panel2" && top->isVisible()) {dock=top;break;}
                if (!dock) return;
                const auto screen=w->screen()->availableGeometry().adjusted(12,12,-12,-12);
                const auto anchor=dock->geometry();
                const int left=qBound(screen.left(),anchor.center().x()-w->width()/2,
                                      qMax(screen.left(),screen.right()-w->width()+1));
                const int top=qBound(screen.top(),anchor.top()-w->height()-12,
                                     qMax(screen.top(),screen.bottom()-w->height()+1));
                if (w->pos()!=QPoint(left,top)) w->move(left,top);
            });
        }
        if (w && w->objectName()=="LXQtPanel panel2"
            && (event->type()==QEvent::LayoutRequest || event->type()==QEvent::Show || event->type()==QEvent::Resize)
            && !w->property("kokageLayoutPending").toBool()) {
            w->setProperty("kokageLayoutPending",true);
            QTimer::singleShot(0,w,[w]() {
                w->setProperty("kokageLayoutPending",false);
                QSettings settings(QStandardPaths::writableLocation(QStandardPaths::ConfigLocation)+"/lxqt/panel.conf",QSettings::IniFormat);
                // Width=1 is the explicit Kokage content-fit mode. Manual widths remain native.
                if (settings.value("panel2/width").toInt()==1 && w->layout() && w->screen()) {
                    const auto screen=w->screen()->geometry();
                    const int limit=qMax(1,screen.width()-24);
                    // QuickLaunch has a zero minimum width even when it contains
                    // more launchers. Count actual embedded buttons so they cannot
                    // disappear beyond a dock sized for the old three-app default.
                    int content=0,count=0;
                    for (auto *button:w->findChildren<QToolButton *>()) {
                        if (!button->isVisible() || button->window()!=w) continue;
                        content+=qMax(40,qMin(button->maximumWidth(),button->sizeHint().width()));
                        ++count;
                    }
                    content+=16+qMax(0,count-1)*4;
                    const int desired=qMin(limit,qMax(224,qMax(content,w->layout()->minimumSize().width())));
                    auto geometry=w->geometry();
                    geometry.setWidth(desired);
                    geometry.moveLeft(screen.x()+(screen.width()-desired)/2);
                    // LXQt owns the vertical position and the corresponding KWin work-area reservation.
                    // LXQt setPanelGeometry uses setFixedSize; geometry alone stays clamped.
                    if (w->minimumWidth()!=desired || w->maximumWidth()!=desired) w->setFixedWidth(desired);
                    if (w->geometry()!=geometry) w->setGeometry(geometry);
                    if (settings.value("panel2/reserve-space",true).toBool()
                        && settings.value("panel2/position").toString().compare("Bottom", Qt::CaseInsensitive)==0
                        && !settings.value("panel2/hidable",false).toBool()) reserveDock(w);
                }
                QPainterPath path;
                path.addRoundedRect(QRectF(w->rect()),12,12);
                w->setMask(QRegion(path.toFillPolygon().toPolygon()));
            });
        }
        if (w && (w->objectName()=="LXQtPanel panel2" || w->objectName()=="TopLevelFancyMenu" || qobject_cast<QMenu *>(w))
            && (event->type()==QEvent::Resize || event->type()==QEvent::Show)) {
            clipPanel(w);
        }
        return QProxyStyle::eventFilter(object,event);
    }
    void polish(QWidget *w) override {
        QProxyStyle::polish(w);
        if(nativeWidgets && qEnvironmentVariable("KOKAGE_LXQT_KWIN")!="1") {
            if(w->objectName()=="toolBar")w->installEventFilter(this);
            return;
        }
        if (w->objectName()=="LXQtPanel panel2" || w->objectName()=="TopLevelFancyMenu" || qobject_cast<QMenu *>(w)) {
            w->installEventFilter(this);
            clipPanel(w);
            if(w->objectName()=="LXQtPanel panel2")w->setAutoFillBackground(true);
        }
        if(w->objectName()=="NotificationArea" || w->objectName()=="Notification" || w->objectName()=="toolBar")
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
    void unpolish(QWidget *w) override {
        w->removeEventFilter(this);
        if (w->objectName()=="LXQtPanel panel2" || w->objectName()=="TopLevelFancyMenu") w->clearMask();
        QProxyStyle::unpolish(w);
    }
    QIcon standardIcon(StandardPixmap icon,const QStyleOption *option=nullptr,const QWidget *widget=nullptr) const override {
        if(icon==SP_TitleBarCloseButton || icon==SP_DialogCloseButton) {
            const auto close=QIcon::fromTheme("window-close");if(!close.isNull())return close;
        }
        return QProxyStyle::standardIcon(icon,option,widget);
    }
    int pixelMetric(PixelMetric metric, const QStyleOption *opt=nullptr, const QWidget *widget=nullptr) const override {
        if(nativeWidgets)return QProxyStyle::pixelMetric(metric,opt,widget);
        switch (metric) {
        case PM_ButtonMargin: return 12;
        case PM_ScrollBarExtent: return 12;
        case PM_ToolBarItemSpacing: return 4;
        case PM_ToolBarIconSize: return 20;
        case PM_MenuHMargin: case PM_MenuVMargin: return 6;
        default: return QProxyStyle::pixelMetric(metric,opt,widget);
        }
    }
    QSize sizeFromContents(ContentsType type, const QStyleOption *opt, const QSize &content,
                           const QWidget *widget=nullptr) const override {
        QSize size=QProxyStyle::sizeFromContents(type,opt,content,widget);
        if(nativeWidgets)return size;
        if (type==CT_PushButton || type==CT_LineEdit || type==CT_ComboBox)
            size.setHeight(qMax(size.height(),controlHeight));
        return size;
    }
    void drawPrimitive(PrimitiveElement pe,const QStyleOption *opt,QPainter *p,const QWidget *widget=nullptr) const override {
        if(nativeWidgets) {QProxyStyle::drawPrimitive(pe,opt,p,widget);return;}
        if (pe!=PE_PanelButtonCommand && pe!=PE_PanelLineEdit) {
            QProxyStyle::drawPrimitive(pe,opt,p,widget); return;
        }
        const bool dark=opt->palette.color(QPalette::Window).lightness()<128;
        const bool focus=opt->state.testFlag(State_HasFocus);
        const bool hover=opt->state.testFlag(State_MouseOver);
        const bool active=opt->state.testFlag(State_Sunken)||opt->state.testFlag(State_On);
        const bool enabled=opt->state.testFlag(State_Enabled);
        QColor fill=pe==PE_PanelLineEdit ? opt->palette.color(QPalette::Base) : opt->palette.color(QPalette::Window);
        if (pe==PE_PanelButtonCommand && (hover||active) && enabled) fill=opt->palette.color(QPalette::Highlight);
        const auto theme=palettes.value(dark?"dark":"light").toObject();
        QColor border(theme.value(focus?"focus":"border").toString());
        if (!border.isValid()) border=opt->palette.color(QPalette::Mid);
        p->save();p->setRenderHint(QPainter::Antialiasing);
        if (!enabled) p->setOpacity(.55);
        p->setPen(QPen(border,focus?2:1));p->setBrush(fill);
        p->drawRoundedRect(QRectF(opt->rect).adjusted(1,1,-1,-1),radius,radius);
        p->restore();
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
