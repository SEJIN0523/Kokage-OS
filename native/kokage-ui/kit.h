// Kokage UI Kit — shared Qt 6 Widgets components for Kokage's own applications.
//
// Every component paints itself from the generated design tokens (tokens.h,
// icondata.h) so it looks the same under Fusion, Breeze or the Kokage style
// plugin. No Q_OBJECT/moc: notifications use std::function callbacks.
// Colors are looked up at paint time from the widget palette (light or dark),
// so a theme switch only needs a repaint. Sizes are logical pixels; HiDPI is
// handled by Qt's device pixel ratio and the text roles' point sizes.
#pragma once
#include "tokens.h"
#include <QAbstractButton>
#include <QComboBox>
#include <QFrame>
#include <QIcon>
#include <QLabel>
#include <QProgressBar>
#include <QPushButton>
#include <QScrollArea>
#include <QSlider>
#include <QToolButton>
#include <functional>

class QBoxLayout;
class QGridLayout;
class QHBoxLayout;
class QVBoxLayout;
class QTimer;

namespace KokageUi {

// ---------------------------------------------------------------- foundations
using Colors = Tokens::Colors;
bool isDark(const QWidget *widget);
bool isDark(const QPalette &palette);
// Azure Light/Dark palettes map to the exact design tokens. Any other palette
// (a user's own LXQt color scheme, high contrast) is mapped onto the same
// semantic roles from its QPalette, so the kit follows custom themes.
const Colors &colorsFor(const QPalette &palette);
const Colors &colors(const QWidget *widget);
// True for any Kokage theme family palette (Azure, Sakura, … in either mode).
bool isAzure(const QPalette &palette);
const Tokens::Theme *themeFor(const QPalette &palette);
inline QColor rgb(unsigned value) { return QColor::fromRgba(value); }
QFont roleFont(const QFont &base, Tokens::TextRole role, double pointSize = 0);
void setRole(QWidget *widget, Tokens::TextRole role);
QLabel *text(const QString &value, Tokens::TextRole role = Tokens::body, QWidget *parent = nullptr);
// Muted secondary text (textSub color, small role by default).
QLabel *note(const QString &value, Tokens::TextRole role = Tokens::small, QWidget *parent = nullptr);
bool reduceMotion();
bool keyboardFocus(const QWidget *widget);

// Icons from design/tools/kit.py, drawn as strokes on a 24-unit grid.
bool hasIcon(const QString &name);
void paintIcon(QPainter &painter, const QString &name, const QRectF &box, const QColor &color, double strokeUnits = -1);
QIcon icon(const QString &name, const QColor &color);
// Paint a 2px focus ring inside rect (keeps hit area and layout unchanged).
void paintFocusRing(QPainter &painter, const QRectF &rect, double radius, const QColor &color);

enum class Tone { Neutral, Accent, Success, Warning, Danger };
QColor toneForeground(const QWidget *widget, Tone tone);
QColor toneBackground(const QWidget *widget, Tone tone);

// ---------------------------------------------------------------- shared painters
// Used by the kit widgets and by the Kokage Qt style plugin, so stock Qt
// controls in every app look like the kit. Rect is the control's full rect.
namespace Paint {
enum State : unsigned { Normal = 0, Hover = 1, Pressed = 2, Disabled = 4, Focus = 8, Checked = 16, Error = 32, ReadOnly = 64 };
enum class Fill { Primary, Secondary, Subtle, Danger };
void control(QPainter &p, const QRectF &r, Fill fill, unsigned state, const Colors &c, double radius = Tokens::radiusControl);
void field(QPainter &p, const QRectF &r, unsigned state, const Colors &c, double radius = Tokens::radiusControl);
void checkBox(QPainter &p, const QRectF &box, Qt::CheckState check, unsigned state, const Colors &c);
void radio(QPainter &p, const QRectF &box, bool on, unsigned state, const Colors &c);
void switchTrack(QPainter &p, const QRectF &track, bool on, unsigned state, const Colors &c);
void scrollBar(QPainter &p, const QRectF &groove, const QRectF &slider, Qt::Orientation orientation, unsigned state, const Colors &c);
void slider(QPainter &p, const QRectF &groove, double ratio, Qt::Orientation orientation, unsigned state, const Colors &c);
void progress(QPainter &p, const QRectF &groove, double ratio, double phase, Qt::Orientation orientation, const Colors &c, unsigned fill);
void row(QPainter &p, const QRectF &r, bool selected, bool hover, bool activeWindow, const Colors &c, double radius = Tokens::radiusMenuItem);
void surface(QPainter &p, const QRectF &r, const Colors &c, double radius = Tokens::radiusCard, bool raised = false);
void tooltip(QPainter &p, const QRectF &r, const Colors &c);
void focusRing(QPainter &p, const QRectF &r, double radius, const Colors &c);
}

// ---------------------------------------------------------------- buttons
class Button : public QPushButton {
public:
    enum class Variant { Primary, Secondary, Subtle, Danger };
    enum class Size { Small, Medium, Large };
    explicit Button(const QString &label, Variant variant = Variant::Secondary, const QString &iconName = {},
                    Size size = Size::Medium, QWidget *parent = nullptr);
    void setVariant(Variant variant);
    void setIconName(const QString &name);
    void setBusy(bool busy);
    bool busy() const { return busy_; }
    QSize sizeHint() const override;
    QSize minimumSizeHint() const override;
protected:
    void paintEvent(QPaintEvent *) override;
    bool event(QEvent *event) override;
private:
    Variant variant_;
    Size size_;
    QString icon_;
    bool busy_ = false;
};

class IconButton : public QToolButton {
public:
    explicit IconButton(const QString &iconName, const QString &label, QWidget *parent = nullptr, int extent = 32);
    void setIconName(const QString &name);
    QSize sizeHint() const override;
protected:
    void paintEvent(QPaintEvent *) override;
private:
    QString icon_;
    int extent_;
};

class Switch : public QAbstractButton {
public:
    explicit Switch(QWidget *parent = nullptr);
    QSize sizeHint() const override;
    void setBusy(bool busy);
protected:
    void paintEvent(QPaintEvent *) override;
    bool event(QEvent *event) override;
private:
    bool busy_ = false;
};

class Segmented : public QWidget {
public:
    explicit Segmented(const QStringList &items, QWidget *parent = nullptr);
    void setCurrentIndex(int index);
    int currentIndex() const { return current_; }
    void setItemEnabled(int index, bool enabled);
    std::function<void(int)> onChanged;
protected:
    void paintEvent(QPaintEvent *) override;
private:
    friend class SegmentButton;
    QList<QAbstractButton *> buttons_;
    int current_ = -1;
    void activate(int index, bool notify);
};

class Dropdown : public QComboBox {
public:
    explicit Dropdown(QWidget *parent = nullptr);
    QSize sizeHint() const override;
protected:
    void paintEvent(QPaintEvent *) override;
};

class Slider : public QSlider {
public:
    explicit Slider(QWidget *parent = nullptr);
    QSize sizeHint() const override;
protected:
    void paintEvent(QPaintEvent *) override;
    void mousePressEvent(QMouseEvent *event) override;
    void mouseMoveEvent(QMouseEvent *event) override;
    void mouseReleaseEvent(QMouseEvent *event) override;
private:
    void setFromPosition(double x);
    bool dragging_ = false;
};

class Tabs : public QWidget {
public:
    explicit Tabs(const QStringList &items, QWidget *parent = nullptr);
    void setCurrentIndex(int index);
    int currentIndex() const { return current_; }
    std::function<void(int)> onChanged;
protected:
    void paintEvent(QPaintEvent *) override;
private:
    friend class TabButton;
    QList<QAbstractButton *> buttons_;
    int current_ = 0;
};

class ProgressBar : public QProgressBar {
public:
    explicit ProgressBar(QWidget *parent = nullptr, Tone tone = Tone::Accent, int thickness = 6);
    void setTone(Tone tone) { tone_ = tone; update(); }
    QSize sizeHint() const override;
    QSize minimumSizeHint() const override;
protected:
    void paintEvent(QPaintEvent *) override;
    void showEvent(QShowEvent *) override;
    void hideEvent(QHideEvent *) override;
private:
    Tone tone_;
    int thickness_;
    QTimer *timer_ = nullptr;
    double phase_ = 0.35;
};

// ---------------------------------------------------------------- display
class Tag : public QWidget {
public:
    explicit Tag(const QString &label, Tone tone = Tone::Neutral, QWidget *parent = nullptr);
    void setLabel(const QString &label);
    void setTone(Tone tone) { tone_ = tone; update(); }
    QSize sizeHint() const override;
    QSize minimumSizeHint() const override { return sizeHint(); }
protected:
    void paintEvent(QPaintEvent *) override;
private:
    QString label_;
    Tone tone_;
};

class InfoBar : public QFrame {
public:
    InfoBar(Tone tone, const QString &title, const QString &body = {}, QWidget *parent = nullptr);
    void setMessage(Tone tone, const QString &title, const QString &body = {});
    Button *addAction(const QString &label);
protected:
    void paintEvent(QPaintEvent *) override;
private:
    Tone tone_;
    QLabel *title_;
    QLabel *body_;
    QHBoxLayout *row_;
};

// Surface card. Header (title, subtitle, trailing widgets) and a body layout.
class Card : public QFrame {
public:
    explicit Card(const QString &title = {}, const QString &subtitle = {}, QWidget *parent = nullptr);
    QVBoxLayout *body() const { return body_; }
    void addTrailing(QWidget *widget);
    // Rows separated by hairlines (SettingRow or any widget).
    void addRow(QWidget *row);
    void setInset(bool inset);
    void setSelected(bool selected) { selected_ = selected; update(); }
protected:
    void paintEvent(QPaintEvent *) override;
    QVBoxLayout *outer_;
    QHBoxLayout *header_ = nullptr;
    QVBoxLayout *body_;
    QWidget *lastRow_ = nullptr;
    bool inset_ = false;
    bool selected_ = false;
};

class SettingRow : public QWidget {
public:
    SettingRow(const QString &title, const QString &description = {}, QWidget *control = nullptr, QWidget *parent = nullptr);
    void setDivider(bool divider) { divider_ = divider; update(); }
    void setControl(QWidget *control);
    void setDescription(const QString &description);
    QLabel *titleLabel() const { return title_; }
protected:
    void paintEvent(QPaintEvent *) override;
    void resizeEvent(QResizeEvent *) override;
private:
    void updateLayout();
    QLabel *title_;
    QLabel *description_;
    QBoxLayout *row_;
    QWidget *control_ = nullptr;
    bool divider_ = false;
};

class StatTile : public Card {
public:
    StatTile(const QString &label, QWidget *parent = nullptr);
    void setValue(const QString &value, const QString &unit = {}, const QString &sub = {}, Tone subTone = Tone::Neutral);
private:
    QLabel *value_;
    QLabel *unit_;
    QLabel *sub_;
};

class PropertyList : public QWidget {
public:
    explicit PropertyList(QWidget *parent = nullptr, int keyWidth = 120);
    void addRow(const QString &key, const QString &value, const QString &tag = {}, Tone tone = Tone::Neutral);
    void clear();
    int rows() const { return rows_; }
private:
    QGridLayout *grid_;
    int rows_ = 0;
};

class StateView : public QWidget {
public:
    enum class Kind { Loading, Empty, Unsupported, Error, Permission };
    StateView(Kind kind, const QString &title, const QString &body = {}, bool inlineLayout = false, QWidget *parent = nullptr);
    Button *addAction(const QString &label, Button::Variant variant = Button::Variant::Secondary);
protected:
    void paintEvent(QPaintEvent *) override;
private:
    Kind kind_;
    bool inline_;
    QWidget *badge_;
    QBoxLayout *actions_;
};

// "권한 필요" strip: lock icon, explanation and one unlock action.
class PermissionGate : public QFrame {
public:
    PermissionGate(const QString &textValue, const QString &action, QWidget *parent = nullptr);
    Button *button() const { return button_; }
protected:
    void paintEvent(QPaintEvent *) override;
private:
    Button *button_;
};

// ---------------------------------------------------------------- dialogs
enum class DialogKind { Confirm, Destructive, Error, Permission };
// Modal question in the Kokage dialog layout (icon, title, body, right-aligned
// actions). Destructive dialogs focus the cancel action. Returns true on accept.
bool ask(QWidget *parent, DialogKind kind, const QString &title, const QString &body,
         const QString &acceptLabel, const QString &cancelLabel = QStringLiteral("취소"));

// ---------------------------------------------------------------- navigation
class PageHeader : public QWidget {
public:
    PageHeader(const QString &title, const QString &subtitle = {}, QWidget *parent = nullptr);
    void addAction(QWidget *widget);
    void setTitle(const QString &title, const QString &subtitle = {});
protected:
    void paintEvent(QPaintEvent *) override;
private:
    QLabel *title_;
    QLabel *subtitle_;
    QHBoxLayout *actions_;
};

class NavSidebar : public QWidget {
public:
    explicit NavSidebar(QWidget *parent = nullptr);
    void setHeading(const QString &title, const QString &subtitle = {});
    void addSection(const QString &title);
    int addItem(const QString &iconName, const QString &label, const QString &description = {});
    void setBadge(int index, const QString &badge);
    void setCurrentIndex(int index);
    int currentIndex() const { return current_; }
    int count() const { return items_.size(); }
    void setCompact(bool compact);
    bool compact() const { return compact_; }
    QString label(int index) const;
    std::function<void(int)> onChanged;
    QSize sizeHint() const override;
protected:
    void paintEvent(QPaintEvent *) override;
private:
    friend class NavItem;
    QVBoxLayout *layout_;
    QList<QAbstractButton *> items_;
    QList<QLabel *> sections_;
    QWidget *heading_ = nullptr;
    int current_ = -1;
    bool compact_ = false;
    void focusRelative(int from, int delta);
};

// Scrollable page: header on top, content column capped at contentMaxWidth.
class Page : public QScrollArea {
public:
    explicit Page(QWidget *parent = nullptr);
    QVBoxLayout *content() const { return content_; }
    void setHeader(QWidget *header);
    void finish();
protected:
    void resizeEvent(QResizeEvent *) override;
private:
    QVBoxLayout *outer_;
    QVBoxLayout *content_;
};

// Responsive row: places children side by side, wraps to a column when narrow.
class FlowRow : public QWidget {
public:
    explicit FlowRow(int minimumItemWidth, QWidget *parent = nullptr);
    void addWidget(QWidget *widget);
protected:
    void resizeEvent(QResizeEvent *event) override;
private:
    void relayout();
    int minimum_;
    QList<QWidget *> widgets_;
    QGridLayout *grid_;
    int columns_ = 0;
};

}
