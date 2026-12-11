// Second consumer of the public kit. No Control Center backend or session bus.
#include "widgets.h"
#include "kit.h"
#include <QLayout>
#include <QPainter>
#include <QImage>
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
    // Kit: every design icon parses and paints; colors follow the palette mode.
    for (const auto *name : {"info", "refresh", "wifi", "battery", "lock", "chevron-down", "check"}) {
        if (!KokageUi::hasIcon(name)) return 6;
        QImage image(24, 24, QImage::Format_ARGB32_Premultiplied);
        image.fill(Qt::transparent);
        QPainter painter(&image);
        KokageUi::paintIcon(painter, name, QRectF(0, 0, 24, 24), Qt::black);
        painter.end();
        bool inked = false;
        for (int y = 0; y < 24 && !inked; ++y)
            for (int x = 0; x < 24 && !inked; ++x) inked = qAlpha(image.pixel(x, y)) > 0;
        if (!inked) return 7;
    }
    QWidget light, dark;
    QPalette lp = stock, dp = stock;
    KokageUi::Tokens::lightPalette(lp);
    KokageUi::Tokens::darkPalette(dp);
    light.setPalette(lp);
    dark.setPalette(dp);
    if (KokageUi::isDark(&light) || !KokageUi::isDark(&dark)) return 8;
    if (KokageUi::colors(&dark).surface != KokageUi::Tokens::darkColors.surface) return 9;
    // Navigation keeps one tab stop and exposes labels to assistive technology.
    KokageUi::NavSidebar side;
    side.addSection("System");
    const int first = side.addItem("info", "Info", "System information");
    const int second = side.addItem("wifi", "Network");
    side.setCurrentIndex(second);
    if (first != 0 || side.currentIndex() != 1 || side.label(0) != "Info") return 10;
    side.setCompact(true);
    if (side.width() != KokageUi::Tokens::sidebarCollapsed) return 11;
    // Controls: segmented emits only on user change; sizes follow tokens.
    KokageUi::Segmented scale({"100%", "150%"});
    int changed = -1;
    scale.onChanged = [&changed](int index) { changed = index; };
    scale.setCurrentIndex(1);
    if (changed != -1 || scale.currentIndex() != 1) return 12;
    KokageUi::Button primary("Apply", KokageUi::Button::Variant::Primary);
    if (primary.sizeHint().height() != KokageUi::Tokens::controlHeight) return 13;
    KokageUi::Card group("Display");
    group.addRow(new KokageUi::SettingRow("Resolution", {}, new KokageUi::Switch));
    group.addRow(new KokageUi::SettingRow("Scale", "Applies after login"));
    if (group.accessibleName() != "Display") return 14;
    // Gekihen: setting rows keep controls within a narrow window, then
    // return to a horizontal layout when expanded. No duplicate controls.
    auto *choice = new KokageUi::Button("Apply selection");
    choice->setFixedWidth(180);
    KokageUi::SettingRow responsive("Long setting title", "Longer supporting description", choice);
    responsive.resize(640, 120);
    responsive.show();
    app.processEvents();
    auto *layout = static_cast<QBoxLayout *>(responsive.layout());
    if (layout->direction() != QBoxLayout::LeftToRight) return 15;
    responsive.resize(320, 180);
    app.processEvents();
    if (layout->direction() != QBoxLayout::TopToBottom || choice->geometry().right() >= responsive.width()) return 16;
    responsive.resize(640, 140);
    app.processEvents();
    if (layout->direction() != QBoxLayout::LeftToRight) return 17;
    // Wrapped two-line heading retains the same content and action.
    KokageUi::PageHeader heading("Display preferences", "Resolution, scale, refresh rate and brightness");
    auto *refresh = new KokageUi::Button("Refresh");
    heading.addAction(refresh);
    heading.resize(300, 140);
    heading.show();
    app.processEvents();
    if (refresh->geometry().right() >= heading.width()) return 18;
    side.setHeading("Kokage", "System settings");
    side.setCompact(false);
    side.show();
    app.processEvents();
    if (side.width() != KokageUi::Tokens::sidebarWidth || side.currentIndex() != second) return 19;
    side.setCompact(true);
    if (side.width() != KokageUi::Tokens::sidebarCollapsed || side.currentIndex() != second) return 20;
    qInfo() << "Qt" << qVersion() << "palettes, navigation, card, icons, kit controls passed";
    return 0;
}
