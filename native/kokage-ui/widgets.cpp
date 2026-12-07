#include "widgets.h"
#include <QtWidgets>

namespace KokageUi {
void setTextRole(QWidget &widget, Tokens::TextRole role) {
    auto font = widget.font();
    font.setPointSizeF(role.points);
    font.setWeight(static_cast<QFont::Weight>(role.weight));
    widget.setFont(font);
}

QLabel *label(const QString &text, QWidget *parent) {
    auto *result = new QLabel(text, parent);
    result->setTextFormat(Qt::PlainText);
    result->setWordWrap(true);
    result->setTextInteractionFlags(Qt::TextSelectableByMouse);
    return result;
}

namespace {
class InfoCard final : public QFrame {
    void paintEvent(QPaintEvent *) override {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        painter.setPen(QPen(palette().mid(), Tokens::borderWidth));
        painter.setBrush(palette().base());
        const qreal inset = Tokens::borderWidth / 2.0;
        painter.drawRoundedRect(QRectF(rect()).adjusted(inset, inset, -inset, -inset),
                                Tokens::cardRadius, Tokens::cardRadius);
    }
};
}

QFrame *card(const QString &title, const QString &value, const QString &icon) {
    auto *frame = new InfoCard;
    frame->setAccessibleName(title);
    auto *layout = new QVBoxLayout(frame);
    const int padding = Tokens::cardPadding;
    layout->setContentsMargins(padding, padding, padding, padding);
    layout->setSpacing(Tokens::labelGap);
    auto *row = new QHBoxLayout;
    if (!icon.isEmpty()) {
        auto *image = new QLabel;
        const auto extent = frame->style()->pixelMetric(QStyle::PM_SmallIconSize);
        image->setPixmap(QIcon::fromTheme(icon).pixmap(QSize(extent, extent), frame->devicePixelRatioF()));
        row->addWidget(image);
    }
    auto *caption = label(title);
    setTextRole(*caption, Tokens::subtitle);
    row->addWidget(caption, 1);
    layout->addLayout(row);
    layout->addWidget(label(value));
    return frame;
}

Sidebar::Sidebar(QWidget *parent) : QListWidget(parent) {
    setObjectName("settingsNav");
    setAccessibleName(tr("설정 페이지"));
    setFrameShape(QFrame::NoFrame);
    setIconSize(QSize(Tokens::sidebarIcon, Tokens::sidebarIcon));
    setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
    setTextElideMode(Qt::ElideRight);
    setSelectionMode(QAbstractItemView::SingleSelection);
    setTextRole(*this, Tokens::label);
    setCompact(false);
}

void Sidebar::addPage(const QString &title, const QString &description, const QIcon &icon) {
    auto *entry = new QListWidgetItem(icon, title, this);
    entry->setData(Qt::UserRole, title);
    entry->setData(Qt::AccessibleTextRole, description);
    entry->setToolTip(description);
    entry->setSizeHint(QSize(0, Tokens::rowHeight));
}

void Sidebar::setCompact(bool compact) {
    setFixedWidth(compact ? Tokens::sidebarCollapsed : Tokens::sidebarWidth);
    for (int row = 0; row < count(); ++row) {
        auto *entry = item(row);
        entry->setText(compact && !entry->icon().isNull() ? QString() : entry->data(Qt::UserRole).toString());
    }
}

void applyAppearance(QWidget &root) {
    const auto desktop = QApplication::palette();
    auto palette = desktop;
    const auto window = desktop.color(QPalette::Window);
    if (window == QColor(Tokens::lightWindow))
        Tokens::lightPalette(palette);
    else if (window == QColor(Tokens::darkWindow))
        Tokens::darkPalette(palette);
    else {
        root.setPalette(QPalette());
        return;
    }
    root.setPalette(palette);
}
}
