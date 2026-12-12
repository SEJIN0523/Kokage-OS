// Native Qt fixture: chrome/layout/action regression, not a file I/O test.
#include <QApplication>
#include <QAction>
#include <QTabBar>
#include <QMainWindow>
#include <QStyleFactory>
#include <QToolBar>
#include <QToolButton>
#include <QLineEdit>
#include <QTabWidget>
#include <QTreeView>
#include <QStandardItemModel>
#include <QStatusBar>
#include <QDir>
#include <QTimer>
#include <QDebug>
#include "tokens.h"
#include "surface-check.h"
#include "livetheme.h"
#include <QJsonDocument>
#include <QFile>
#include <QScreen>
#include <QHeaderView>

int main(int argc, char **argv) {
    QApplication app(argc, argv);
    auto *style=QStyleFactory::create("Kokage");
    if (!style) return 1;
    app.setStyle(style);
    QMainWindow window;
    window.setWindowTitle(QStringLiteral("Kokage Files — Qt chrome fixture"));
    auto *toolbar=window.addToolBar("Navigation");
    toolbar->setObjectName("toolBar");
    auto *back=toolbar->addAction("Back");
    back->setObjectName("actionGoBack");
    back->setShortcut(QKeySequence("Alt+Left"));
    auto *computer=new QAction("Computer", &window);
    computer->setObjectName("actionComputer");
    auto *go=toolbar->addAction("Go"); go->setObjectName("actionGo");
    auto *path=new QLineEdit(QStringLiteral("/home/live/문서"));
    toolbar->addWidget(path);
    auto *tabs=new QTabWidget;
    tabs->setTabsClosable(true);
    QStandardItemModel model;
    model.setHorizontalHeaderLabels({"이름", "크기", "종류"});
    for (const auto &name: {"프로젝트", "디자인 가이드.pdf", "여행 사진.png", "메모.txt"}) {
        QList<QStandardItem *> row;
        row << new QStandardItem(QString::fromUtf8(name)) << new QStandardItem("—") << new QStandardItem("문서");
        model.appendRow(row);
    }
    auto *view=new QTreeView;
    view->setModel(&model);
    view->setRootIsDecorated(false);
    view->setSelectionMode(QAbstractItemView::ExtendedSelection);
    view->setSelectionBehavior(QAbstractItemView::SelectRows);
    view->setColumnWidth(0,360);
    tabs->addTab(view, "문서");
    tabs->addTab(new QWidget,"다운로드");
    window.setCentralWidget(tabs);
    window.statusBar()->showMessage("4개 항목 · Qt 테스트 데이터");
    window.resize(960,640);
    window.show();
    QTimer::singleShot(100,&app,[&]{
        if (!toolbar->property("kokageFilesReady").toBool() || !path->isEnabled() ||
            back->shortcut()!=QKeySequence("Alt+Left") || view->model()!=&model ||
            view->selectionMode()!=QAbstractItemView::ExtendedSelection || !tabs->tabsClosable()) app.exit(2);
        else {
            auto *storage=toolbar->findChild<QAction *>("kokageStorageOverview");
            if (!storage || toolbar->actions().count(storage)!=1 || tabs->tabBar()->expanding()) {app.exit(3);return;}
            // Show/hide must not duplicate injected actions or stylesheet contents.
            const auto sheet=window.styleSheet();
            toolbar->hide();toolbar->show();app.processEvents();
            if (sheet!=window.styleSheet() || toolbar->actions().count(storage)!=1) {app.exit(4);return;}
            QDir().mkpath("artifacts/ui-polish");
            if (window.size()!=QSize(960,640) || window.screen()->availableGeometry().size()!=QSize(1440,900)) {
                qCritical("FAIL: logical geometry differs from 960x640 in a 1440x900 work area");app.exit(11);return;
            }
            bool surfacesPass=true;
            QJsonArray surfaces;
            for (bool dark: {false,true}) {
                QPalette palette=app.palette();
                if (dark) KokageUi::Tokens::darkPalette(palette); else KokageUi::Tokens::lightPalette(palette);
                app.setPalette(palette); app.processEvents();
                QApplication::setActiveWindow(&window);
                view->setCurrentIndex(model.index(1,0));
                QJsonObject row{{"mode",dark?"dark":"light"},{"qt",qVersion()},{"qpa",QGuiApplication::platformName()},
                    {"logical_screen",SurfaceCheck::rect(window.screen()->geometry())},
                    {"available_geometry",SurfaceCheck::rect(window.screen()->availableGeometry())},
                    {"client_geometry",SurfaceCheck::rect(window.geometry())},{"dpr",window.devicePixelRatioF()},
                    {"application_palette",SurfaceCheck::palette(app.palette())}};
                QJsonArray checks;
                const auto &colors=dark?KokageUi::Tokens::darkColors:KokageUi::Tokens::lightColors;
                checks.append(SurfaceCheck::sample(view->viewport(),QPoint(view->viewport()->width()-30,view->viewport()->height()-30),QColor::fromRgba(colors.surface)));
                checks.append(SurfaceCheck::sample(path,QPoint(path->width()-22,path->height()/2),QColor::fromRgba(colors.surface)));
                checks.append(SurfaceCheck::sample(toolbar,QPoint(3,3),QColor::fromRgba(colors.bar)));
                for (const auto &check:checks) if(!check.toObject()["pass"].toBool()) surfacesPass=false;
                row["surfaces"]=checks;
                const auto textArea=view->visualRect(model.index(0,0)).adjusted(24,0,-4,0);
                row["text"]=SurfaceCheck::ink(view->viewport(),textArea,QColor::fromRgba(colors.surface),QColor::fromRgba(colors.text));
                if(!row["text"].toObject()["pass"].toBool())surfacesPass=false;
                surfaces.append(row);
                if (!window.grab().save(QString("artifacts/ui-polish/files-fixture-%1-%2x.png").arg(dark?"dark":"light").arg(window.devicePixelRatioF()))) {app.exit(5);return;}
            }
            // Existing watcher must never replace a custom user's palette.
            QPalette personal=app.palette();personal.setColor(QPalette::Window,QColor("#2d2436"));personal.setColor(QPalette::Base,QColor("#332b3a"));
            app.setPalette(personal);app.processEvents();
            const auto customBefore=app.palette();KokageLiveTheme::apply({"azure","dark"});
            if(app.palette()!=customBefore) {qCritical("FAIL: custom palette overwritten");app.exit(12);return;}
            auto custom=SurfaceCheck::sample(view->viewport(),{view->viewport()->width()-30,view->viewport()->height()-30},personal.color(QPalette::Base));
            if(!custom["pass"].toBool()){qCritical("FAIL: custom surface stale");app.exit(13);return;}
            surfaces.append(QJsonObject{{"mode","custom"},{"surfaces",QJsonArray{custom}}});
            const QString label=qEnvironmentVariable("KOKAGE_QA_LABEL","candidate");
            QFile report(QString("artifacts/ui-polish/fixture-%1-%2x.json").arg(label).arg(window.devicePixelRatioF()));
            if(!report.open(QIODevice::WriteOnly)) {app.exit(6);return;}
            report.write(QJsonDocument(surfaces).toJson());report.close();
            if (!surfacesPass) {qCritical("FAIL: rendered surfaces disagree with theme roles; see fixture JSON");app.exit(10);return;}
            qInfo("PASS: Files chrome, Korean names, action/selection preservation, repeat-show and live palette");
            app.quit();
        }
    });
    return app.exec();
}
