#include "widgets.h"
#include <QtWidgets>
#include <QJsonDocument>
#include <QJsonObject>

namespace KokageUi {
QLabel *label(const QString &text, QWidget *parent) {
    auto *result = new QLabel(text, parent);
    result->setTextFormat(Qt::PlainText);
    result->setWordWrap(true);
    result->setTextInteractionFlags(Qt::TextSelectableByMouse);
    return result;
}

QFrame *card(const QString &title, const QString &value, const QString &icon) {
    auto *frame = new QFrame;
    frame->setProperty("role", "card");
    auto *layout = new QVBoxLayout(frame);
    auto *row = new QHBoxLayout;
    if (!icon.isEmpty()) {
        auto *image = new QLabel;
        const auto extent = frame->style()->pixelMetric(QStyle::PM_SmallIconSize);
        image->setPixmap(QIcon::fromTheme(icon).pixmap(QSize(extent, extent), frame->devicePixelRatioF()));
        row->addWidget(image);
    }
    auto *caption = label(title);
    caption->setProperty("role", "caption");
    row->addWidget(caption, 1);
    layout->addLayout(row);
    auto *body = label(value);
    auto font = body->font();
    font.setWeight(QFont::DemiBold);
    body->setFont(font);
    layout->addWidget(body);
    return frame;
}

void applyAppearance(QWidget &root) {
    // Desktop owns palette, icon theme and fonts. Respect a custom palette.
    static const QJsonObject tokens = [] {
        QFile file(QStandardPaths::locate(QStandardPaths::GenericDataLocation,
                                          "kokage/design/kokage-tokens.json"));
        if (!file.open(QIODevice::ReadOnly)) return QJsonObject{};
        return QJsonDocument::fromJson(file.readAll()).object();
    }();
    const auto palette = QApplication::palette();
    const auto window = palette.color(QPalette::Window);
    const auto azure = tokens["themes"].toObject()["azure"].toObject();
    const auto colors = azure[window.lightness() < 128 ? "dark" : "light"].toObject();
    if (window != QColor(colors["window"].toString())) {
        if (!root.styleSheet().isEmpty()) root.setStyleSheet(QString());
        return;
    }
    const auto radius = tokens["radius"].toObject()["card"].toInt();
    const auto line = tokens["line"].toObject()["width"].toInt();
    const auto style = QStringLiteral(
        "QFrame[role=card], QPushButton[role=mode] { background:%1; border:%2px solid %3; border-radius:%4px; }"
        "QPushButton[role=mode]:checked { background:%5; border-color:%6; }"
        "QPushButton[role=mode]:focus { border-color:%7; }"
        "QLabel[role=caption] { color:%8; } QLabel[role=modeBadge] { color:%6; font-weight:bold; }")
        .arg(colors["surface"].toString()).arg(line).arg(colors["border"].toString()).arg(radius)
        .arg(colors["selection"].toString(), colors["accent"].toString(), colors["focus"].toString(),
             colors["textSub"].toString());
    if (root.styleSheet() != style) root.setStyleSheet(style);
}
}
