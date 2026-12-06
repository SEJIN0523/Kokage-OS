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

class KokageStyle final : public QProxyStyle {
    int radius = 6;
    QJsonObject palettes;
public:
    KokageStyle() : QProxyStyle(QStyleFactory::create("Fusion")) {
        setObjectName("Kokage");
        QFile file("/usr/share/kokage/azure/design-tokens.json");
        if (file.open(QIODevice::ReadOnly)) {
            const auto root = QJsonDocument::fromJson(file.readAll()).object();
            palettes = root.value("palettes").toObject();
            radius = qBound(0, root.value("radius").toObject().value("control").toInt(6), 12);
        }
    }
    // X Shape clipping avoids black ARGB corners without a compositor.
    void clipPanel(QWidget *w) {
        QPainterPath path;
        path.addRoundedRect(QRectF(w->rect()),12,12);
        w->setMask(QRegion(path.toFillPolygon().toPolygon()));
    }
    bool eventFilter(QObject *object,QEvent *event) override {
        auto *w=qobject_cast<QWidget *>(object);
        if (w && (event->type()==QEvent::Resize || event->type()==QEvent::Show)) {
            clipPanel(w);
        }
        return QProxyStyle::eventFilter(object,event);
    }
    void polish(QWidget *w) override {
        QProxyStyle::polish(w);
        if (w->objectName()=="LXQtPanel panel2" || w->objectName()=="TopLevelFancyMenu") {
            w->installEventFilter(this);
            clipPanel(w);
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
    int pixelMetric(PixelMetric metric, const QStyleOption *opt=nullptr, const QWidget *widget=nullptr) const override {
        switch (metric) {
        case PM_ButtonMargin: return 12;
        case PM_ScrollBarExtent: return 12;
        case PM_ToolBarItemSpacing: return 4;
        case PM_MenuHMargin: case PM_MenuVMargin: return 6;
        default: return QProxyStyle::pixelMetric(metric,opt,widget);
        }
    }
    void drawPrimitive(PrimitiveElement pe,const QStyleOption *opt,QPainter *p,const QWidget *widget=nullptr) const override {
        if (pe!=PE_PanelButtonCommand && pe!=PE_PanelLineEdit) {
            QProxyStyle::drawPrimitive(pe,opt,p,widget); return;
        }
        const bool dark=opt->palette.color(QPalette::Window).lightness()<128;
        const bool focus=opt->state.testFlag(State_HasFocus);
        const bool hover=opt->state.testFlag(State_MouseOver);
        const bool active=opt->state.testFlag(State_Sunken)||opt->state.testFlag(State_On);
        const bool enabled=opt->state.testFlag(State_Enabled);
        QColor fill=pe==PE_PanelLineEdit ? opt->palette.color(QPalette::Base) : opt->palette.color(QPalette::Window);
        if ((hover||active) && enabled) fill=opt->palette.color(QPalette::Highlight);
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
