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
            for (bool dark: {false,true}) {
                QPalette palette=app.palette();
                if (dark) KokageUi::Tokens::darkPalette(palette); else KokageUi::Tokens::lightPalette(palette);
                app.setPalette(palette); app.processEvents();
                view->setCurrentIndex(model.index(1,0));
                if (!window.grab().save(QString("artifacts/ui-polish/files-fixture-%1-%2x.png").arg(dark?"dark":"light").arg(window.devicePixelRatioF()))) {app.exit(5);return;}
            }
            qInfo("PASS: Files chrome, Korean names, action/selection preservation, repeat-show and live palette");
            app.quit();
        }
    });
    return app.exec();
}
