// Test-only LD_PRELOAD observer for unmodified Qt6 applications in isolated CI.
// Never installed in a product package. Reads requests only under a test HOME.
#include <QApplication>
#include <QMainWindow>
#include <QScrollArea>
#include <QScrollBar>
#include <QCursor>
#include <QTimer>
#include <QFile>
#include <QFileInfo>
#include <QDir>
#include <QJsonDocument>
#include <QJsonArray>
#include <QScreen>
#include <QAbstractItemView>
#include <QTreeView>
#include <QHeaderView>
#include <QLineEdit>
#include <QInputMethodEvent>
#include <QTabBar>
#include <QAction>
#include <QToolBar>
#include <QStandardPaths>
#include <QStyle>
#include "surface-check.h"
#include "tokens.h"
namespace {
void startObserver() {
    const QString folder=qEnvironmentVariable("KOKAGE_QA_DIR");
    if(folder.isEmpty())return;
    QTimer::singleShot(0,qApp,[folder]{
        auto *timer=new QTimer(qApp);timer->setInterval(100);
        QObject::connect(timer,&QTimer::timeout,qApp,[folder]{
            QFile request(folder+"/request.json");
            if(!request.open(QIODevice::ReadOnly))return;
            const auto input=QJsonDocument::fromJson(request.readAll()).object();request.close();request.remove();
            const auto id=input["id"].toInt();
            if(input["command"]=="focus-scroll") {
                for(auto *w:QApplication::allWidgets())if(auto *area=qobject_cast<QScrollArea *>(w)) {
                    if(area->isVisible() && area->objectName()!="kokageNavigationScroll" && area->viewport()->width()>300) {
                        area->setFocus();QCursor::setPos(area->viewport()->mapToGlobal(QPoint(3,area->viewport()->height()/2)));break;
                    }
                }
            }
            if(input["command"]=="resize") {
                for(auto *w:QApplication::topLevelWidgets()) if(w->isVisible() && qobject_cast<QMainWindow *>(w)) {
                    w->showNormal();w->resize(input["width"].toInt(),input["height"].toInt());break;
                }
            }
            if(input["command"]=="input") {
                QInputMethodEvent event;event.setCommitString(input["value"].toString());
                if(auto *focus=QApplication::focusWidget()) QApplication::sendEvent(focus,&event);
            }
            if(input["command"]=="action") {
                const auto name=input["name"].toString();
                for(auto *w:QApplication::topLevelWidgets()) if(auto *a=w->findChild<QAction *>(name)) {
                    QTimer::singleShot(0,a,[a]{a->trigger();}); break;
                }
            }
            QJsonArray widgets,windows,actions;
            const auto appPalette=QApplication::palette();
            const auto windowColor=appPalette.color(QPalette::Window);
            const KokageUi::Tokens::Colors *colors=nullptr;
            QString family,variant;
            for(const auto &theme:KokageUi::Tokens::themes)if(QRgb(theme.colors->window)==windowColor.rgba()) {
                colors=theme.colors;family=QLatin1String(theme.family);variant=QLatin1String(theme.variant);
            }
            for(auto *w:QApplication::allWidgets()) {
                if(!w->isVisible())continue;
                QJsonObject row{{"class",w->metaObject()->className()},{"name",w->objectName()},
                    {"geometry",SurfaceCheck::rect(w->geometry())},{"window_geometry",SurfaceCheck::rect(QRect(w->mapTo(w->window(),QPoint()),w->size()))},
                    {"palette",SurfaceCheck::palette(w->palette())},{"explicit_palette",w->testAttribute(Qt::WA_SetPalette)},
                    {"style",w->style()->metaObject()->className()},{"style_object",w->style()->objectName()},{"stylesheet",w->styleSheet()}};
                if(auto *view=qobject_cast<QAbstractItemView *>(w)) {
                    row["rows"]=view->model()?view->model()->rowCount(view->rootIndex()):-1;
                    QJsonArray selected;
                    if(view->selectionModel())for(const auto &index:view->selectionModel()->selectedRows())selected.append(index.data().toString());
                    row["selected"]=selected;
                    if(colors && view->viewport()->width()>300 && view->model() && view->model()->rowCount(view->rootIndex())<6) {
                        const bool header=qobject_cast<QHeaderView *>(view);
                        row["surface_kind"]=header?"header-sunken":"file-base";
                        const QPoint point(view->viewport()->width()-30,header?view->viewport()->height()/2:view->viewport()->height()-30);
                        row["surface"]=SurfaceCheck::sample(view->viewport(),point,QColor::fromRgba(header?colors->surfaceSunken:colors->surface));
                        if(!header && view->model()->rowCount(view->rootIndex())>0) {
                            auto textArea=view->visualRect(view->model()->index(0,0,view->rootIndex()));
                            textArea.adjust(qMax(32,view->iconSize().width()+12),0,-4,0);
                            const auto index=view->model()->index(0,0,view->rootIndex());
                            const bool selected=view->selectionModel() && view->selectionModel()->isSelected(index);
                            row["text"]=SurfaceCheck::ink(view->viewport(),textArea,QColor::fromRgba(selected?colors->selection:colors->surface),QColor::fromRgba(colors->text));
                        }
                    }
                }
                if(auto *edit=qobject_cast<QLineEdit *>(w))row["text"]=edit->text();
                if(auto *tabs=qobject_cast<QTabBar *>(w)) {
                    QJsonArray names;for(int i=0;i<tabs->count();++i)names.append(tabs->tabText(i));
                    row["tabs"]=names;row["current_tab"]=tabs->currentIndex();
                }
                if(auto *bar=qobject_cast<QScrollBar *>(w)) {
                    row["minimum"]=bar->minimum();row["maximum"]=bar->maximum();row["value"]=bar->value();row["orientation"]=int(bar->orientation());
                    for(auto *parent=bar->parentWidget();parent;parent=parent->parentWidget())if(qobject_cast<QAbstractScrollArea *>(parent)){row["owner_scroll"]=parent->objectName();break;}
                }
                row["has_focus"]=w->hasFocus();row["visible_region_empty"]=w->visibleRegion().isEmpty();
                widgets.append(row);
                if(!w->isWindow())continue;
                auto *screen=w->screen();
                const QString file=QString("%1/%2-window-%3.png").arg(folder).arg(id).arg(windows.size());
                w->grab().save(file);
                windows.append(QJsonObject{{"native_id",QString::number(w->winId())},{"title",w->windowTitle()},{"class",w->metaObject()->className()},
                    {"file",QFileInfo(file).fileName()},{"geometry",SurfaceCheck::rect(w->geometry())},
                    {"frame_geometry",SurfaceCheck::rect(w->frameGeometry())},{"dpr",w->devicePixelRatioF()},
                    {"screen",SurfaceCheck::rect(screen->geometry())},{"available",SurfaceCheck::rect(screen->availableGeometry())},
                    {"png_size",QJsonArray{qRound(w->width()*w->devicePixelRatioF()),qRound(w->height()*w->devicePixelRatioF())}}});
                for(auto *a:w->findChildren<QAction *>())actions.append(QJsonObject{{"name",a->objectName()},{"text",a->text()},{"enabled",a->isEnabled()},{"checked",a->isChecked()}});
            }
            QJsonObject reply{{"id",id},{"qt",qVersion()},{"qpa",QGuiApplication::platformName()},
                {"active_window",QApplication::activeWindow()?QString::number(QApplication::activeWindow()->winId()):QString()},{"app",QCoreApplication::applicationName()},{"app_palette",SurfaceCheck::palette(appPalette)},
                {"theme_recognized",colors!=nullptr},{"theme_family",family},{"theme_variant",variant},{"windows",windows},{"widgets",widgets},{"actions",actions}};
            QFile response(folder+QString("/response-%1.json").arg(id));
            if(response.open(QIODevice::WriteOnly))response.write(QJsonDocument(reply).toJson());
        });
        timer->start();
    });
}
Q_COREAPP_STARTUP_FUNCTION(startObserver)
}
