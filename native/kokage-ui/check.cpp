// Second consumer of the public kit. No Control Center backend or session bus.
#include "widgets.h"
#include <QApplication>
#include <QLabel>
#include <QDebug>
#include <QStyle>
#include <memory>

int main(int argc, char **argv) {
    QApplication app(argc, argv);
    QWidget root;
    const QPalette stock = app.palette();
    for (bool dark : {false, true}) {
        QPalette expected = stock;
        if (dark) KokageUi::Tokens::darkPalette(expected);
        else KokageUi::Tokens::lightPalette(expected);
        QPalette desktop = stock;
        desktop.setColor(QPalette::Window, expected.color(QPalette::Window));
        app.setPalette(desktop);
        KokageUi::applyAppearance(root);
        for (const auto group : {QPalette::Active, QPalette::Inactive, QPalette::Disabled})
            for (const auto role : {QPalette::Text, QPalette::Highlight, QPalette::Base, QPalette::LinkVisited})
                if (root.palette().color(group, role) != expected.color(group, role)) return 1;
    }
    QPalette personal = stock;
    personal.setColor(QPalette::Window, Qt::green);
    app.setPalette(personal);
    KokageUi::applyAppearance(root);
    if (root.palette().window() != personal.window() || !root.styleSheet().isEmpty()) return 2;
    KokageUi::Sidebar nav;
    nav.addPage("System", "System information", app.style()->standardIcon(QStyle::SP_ComputerIcon));
    nav.setCurrentRow(0);
    nav.setCompact(true);
    if (!nav.item(0)->text().isEmpty() || nav.item(0)->data(Qt::AccessibleTextRole) != "System information") return 3;
    nav.setCompact(false);
    if (nav.currentRow() != 0 || nav.item(0)->text() != "System") return 4;
    std::unique_ptr<QFrame> frame(KokageUi::card("CPU", "AMD"));
    if (frame->accessibleName() != "CPU" || frame->findChildren<QLabel *>().size() != 2) return 5;
    qInfo() << "Qt" << qVersion() << "active/disabled/custom palettes, compact navigation, and card passed";
    return 0;
}
