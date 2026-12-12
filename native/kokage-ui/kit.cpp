#include "kit.h"
#include "icondata.h"
#include <QtWidgets>
#include <cmath>

namespace KokageUi {

// ================================================================ foundations

bool isDark(const QPalette &palette) { return palette.color(QPalette::Window).lightness() < 128; }

bool isDark(const QWidget *widget) { return isDark(widget ? widget->palette() : QApplication::palette()); }

// A Kokage theme family palette (any family, either mode), or nullptr.
const Tokens::Theme *themeFor(const QPalette &palette) {
    const QRgb window = palette.color(QPalette::Window).rgba();
    for (const auto &theme : Tokens::themes)
        if (window == QRgb(theme.colors->window)) return &theme;
    return nullptr;
}

bool isAzure(const QPalette &palette) { return themeFor(palette) != nullptr; }

namespace {
unsigned mix(const QColor &a, const QColor &b, double t) {
    return qRgba(qRound(a.red() * (1 - t) + b.red() * t), qRound(a.green() * (1 - t) + b.green() * t),
                 qRound(a.blue() * (1 - t) + b.blue() * t), 255);
}

Colors derive(const QPalette &p) {
    // Start from the matching Azure mode so status hues keep their contrast,
    // then take every neutral and the accent from the user's palette.
    Colors c = isDark(p) ? Tokens::darkColors : Tokens::lightColors;
    const QColor window = p.color(QPalette::Window), base = p.color(QPalette::Base), text = p.color(QPalette::WindowText);
    const QColor button = p.color(QPalette::Button), highlight = p.color(QPalette::Highlight), mid = p.color(QPalette::Mid);
    c.wall = c.window = c.surfaceSunken = c.field = window.rgba();
    c.surface = c.surfaceRaised = c.tile = c.knob = base.rgba();
    c.bar = mix(window, base, 0.5);
    c.text = text.rgba();
    c.textSub = mix(text, window, 0.35);
    const QColor disabled = p.color(QPalette::Disabled, QPalette::WindowText);
    c.disabled = disabled == text ? mix(text, window, 0.6) : disabled.rgba();
    c.border = c.tileBorder = c.track = mix(mid, window, 0.25);
    c.line = mix(mid, window, 0.6);
    c.strokeStrong = mix(text, window, 0.55);
    c.accent = c.accentDeco = c.focus = c.iconAccent = c.link = highlight.rgba();
    c.onAccent = p.color(QPalette::HighlightedText).rgba();
    c.accentHover = mix(highlight, text, 0.12);
    c.accentPressed = mix(highlight, text, 0.24);
    c.selection = c.chip = c.infoBg = mix(highlight, base, 0.82);
    c.controlBg = button.rgba();
    c.controlHover = c.rowHover = mix(button, text, 0.05);
    c.controlPressed = mix(button, text, 0.10);
    c.iconBase = text.rgba();
    c.tooltipBg = c.tooltipBorder = p.color(QPalette::ToolTipBase).rgba();
    c.tooltipText = p.color(QPalette::ToolTipText).rgba();
    return c;
}
}

const Colors &colorsFor(const QPalette &palette) {
    const QRgb window = palette.color(QPalette::Window).rgba();
    if (window == QRgb(Tokens::lightColors.window)) return Tokens::lightColors;
    if (window == QRgb(Tokens::darkColors.window)) return Tokens::darkColors;
    if (const auto *theme = themeFor(palette)) return *theme->colors;
    static thread_local QHash<qint64, Colors> cache;
    const qint64 key = palette.cacheKey();
    auto it = cache.find(key);
    if (it == cache.end()) {
        if (cache.size() > 32) cache.clear();
        it = cache.insert(key, derive(palette));
    }
    return *it;
}

const Colors &colors(const QWidget *widget) { return colorsFor(widget ? widget->palette() : QApplication::palette()); }

QFont roleFont(const QFont &base, Tokens::TextRole role, double pointSize) {
    QFont font = base;
    font.setPointSizeF(pointSize > 0 ? pointSize : role.points);
    font.setWeight(static_cast<QFont::Weight>(role.weight));
    return font;
}

void setRole(QWidget *widget, Tokens::TextRole role) {
    widget->setFont(roleFont(widget->font(), role));
}

namespace {
// A label whose color follows the semantic token at paint time.
class ToneLabel final : public QLabel {
public:
    enum class Ink { Text, Sub, Accent, Success, Warning, Danger, Disabled };
    ToneLabel(const QString &value, Ink ink, QWidget *parent) : QLabel(value, parent), ink_(ink) {}
    void setInk(Ink ink) { ink_ = ink; update(); }
protected:
    void paintEvent(QPaintEvent *event) override {
        const auto &c = colors(this);
        unsigned value = c.text;
        switch (ink_) {
        case Ink::Text: value = c.text; break;
        case Ink::Sub: value = c.textSub; break;
        case Ink::Accent: value = c.accent; break;
        case Ink::Success: value = c.success; break;
        case Ink::Warning: value = c.warning; break;
        case Ink::Danger: value = c.danger; break;
        case Ink::Disabled: value = c.disabled; break;
        }
        auto pal = palette();
        const QColor color = isEnabled() ? rgb(value) : rgb(c.disabled);
        if (pal.color(QPalette::WindowText) != color) {
            pal.setColor(QPalette::WindowText, color);
            pal.setColor(QPalette::Text, color);
            setPalette(pal);
        }
        QLabel::paintEvent(event);
    }
private:
    Ink ink_;
};

ToneLabel *inkLabel(const QString &value, Tokens::TextRole role, ToneLabel::Ink ink, QWidget *parent = nullptr) {
    auto *label = new ToneLabel(value, ink, parent);
    label->setTextFormat(Qt::PlainText);
    label->setWordWrap(true);
    label->setFont(roleFont(label->font(), role));
    return label;
}

ToneLabel::Ink inkForTone(Tone tone) {
    switch (tone) {
    case Tone::Accent: return ToneLabel::Ink::Accent;
    case Tone::Success: return ToneLabel::Ink::Success;
    case Tone::Warning: return ToneLabel::Ink::Warning;
    case Tone::Danger: return ToneLabel::Ink::Danger;
    default: return ToneLabel::Ink::Sub;
    }
}
}

QLabel *text(const QString &value, Tokens::TextRole role, QWidget *parent) {
    return inkLabel(value, role, ToneLabel::Ink::Text, parent);
}

QLabel *note(const QString &value, Tokens::TextRole role, QWidget *parent) {
    return inkLabel(value, role, ToneLabel::Ink::Sub, parent);
}

bool reduceMotion() {
    // Environment only: the Kokage style itself asks this from styleHint().
    static const bool reduce = qEnvironmentVariableIsSet("KOKAGE_REDUCE_MOTION");
    return reduce;
}

bool keyboardFocus(const QWidget *widget) {
    return widget->hasFocus() && widget->window() && widget->window()->testAttribute(Qt::WA_KeyboardFocusChange);
}

QColor toneForeground(const QWidget *widget, Tone tone) {
    const auto &c = colors(widget);
    switch (tone) {
    case Tone::Accent: return rgb(c.accent);
    case Tone::Success: return rgb(c.success);
    case Tone::Warning: return rgb(c.warning);
    case Tone::Danger: return rgb(c.danger);
    default: return rgb(c.textSub);
    }
}

QColor toneBackground(const QWidget *widget, Tone tone) {
    const auto &c = colors(widget);
    switch (tone) {
    case Tone::Accent: return rgb(c.selection);
    case Tone::Success: return rgb(c.successBg);
    case Tone::Warning: return rgb(c.warningBg);
    case Tone::Danger: return rgb(c.dangerBg);
    default: return rgb(c.track);
    }
}

// ---------------------------------------------------------------- icons
namespace {
QPainterPath parsePath(const char *data) {
    QPainterPath path;
    const QString source = QString::fromLatin1(data);
    static const QRegularExpression token(QStringLiteral("[MLCZ]|-?\\d*\\.?\\d+(?:e-?\\d+)?"));
    QList<QString> tokens;
    for (auto it = token.globalMatch(source); it.hasNext();) tokens.append(it.next().captured());
    QChar command;
    for (int i = 0; i < tokens.size();) {
        if (tokens[i].size() == 1 && tokens[i][0].isLetter()) command = tokens[i++][0];
        auto number = [&] { return tokens.value(i++).toDouble(); };
        if (command == 'M') { const double x = number(); path.moveTo(x, number()); }
        else if (command == 'L') { const double x = number(); path.lineTo(x, number()); }
        else if (command == 'C') {
            const double a = number(), b = number(), c = number(), d = number(), e = number();
            path.cubicTo(a, b, c, d, e, number());
        } else if (command == 'Z') path.closeSubpath();
        else ++i;
    }
    return path;
}

const QHash<QString, QPainterPath> &iconPaths() {
    static const auto paths = [] {
        QHash<QString, QPainterPath> result;
        for (const auto &entry : IconData::entries) result.insert(QString::fromLatin1(entry.name), parsePath(entry.path));
        return result;
    }();
    return paths;
}

class StrokeIconEngine final : public QIconEngine {
public:
    StrokeIconEngine(const QString &name, const QColor &color) : name_(name), color_(color) {}
    void paint(QPainter *painter, const QRect &rect, QIcon::Mode mode, QIcon::State) override {
        QColor color = color_;
        if (mode == QIcon::Disabled) color.setAlphaF(0.45);
        paintIcon(*painter, name_, rect, color);
    }
    QPixmap pixmap(const QSize &size, QIcon::Mode mode, QIcon::State state) override {
        return scaledPixmap(size, mode, state, 1.0);
    }
    QPixmap scaledPixmap(const QSize &size, QIcon::Mode mode, QIcon::State state, qreal scale) override {
        QPixmap image(size * scale);
        image.fill(Qt::transparent);
        image.setDevicePixelRatio(scale);
        QPainter painter(&image);
        paint(&painter, QRect(QPoint(), size), mode, state);
        return image;
    }
    QIconEngine *clone() const override { return new StrokeIconEngine(name_, color_); }
private:
    QString name_;
    QColor color_;
};
}

bool hasIcon(const QString &name) { return iconPaths().contains(name); }

void paintIcon(QPainter &painter, const QString &name, const QRectF &box, const QColor &color, double strokeUnits) {
    const auto it = iconPaths().constFind(name);
    if (it == iconPaths().constEnd()) return;
    const double size = qMin(box.width(), box.height());
    if (strokeUnits <= 0) strokeUnits = size >= 18 ? 1.8 : 2.0;
    painter.save();
    painter.setRenderHint(QPainter::Antialiasing);
    painter.translate(box.center().x() - size / 2, box.center().y() - size / 2);
    painter.scale(size / 24.0, size / 24.0);
    QPen pen(color, strokeUnits, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin);
    painter.setPen(pen);
    painter.setBrush(Qt::NoBrush);
    painter.drawPath(*it);
    painter.restore();
}

QIcon icon(const QString &name, const QColor &color) { return QIcon(new StrokeIconEngine(name, color)); }

void paintFocusRing(QPainter &painter, const QRectF &rect, double radius, const QColor &color) {
    painter.save();
    painter.setRenderHint(QPainter::Antialiasing);
    painter.setPen(QPen(color, Tokens::lineFocus));
    painter.setBrush(Qt::NoBrush);
    painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), qMax(0.0, radius - 1), qMax(0.0, radius - 1));
    painter.restore();
}

namespace {
void fillRounded(QPainter &painter, const QRectF &rect, double radius, const QColor &fill, const QColor &border = {}, double width = 1) {
    painter.save();
    painter.setRenderHint(QPainter::Antialiasing);
    if (border.isValid()) {
        painter.setPen(QPen(border, width));
        const double inset = width / 2;
        painter.setBrush(fill.isValid() ? QBrush(fill) : QBrush(Qt::NoBrush));
        painter.drawRoundedRect(rect.adjusted(inset, inset, -inset, -inset), radius - inset, radius - inset);
    } else if (fill.isValid()) {
        painter.setPen(Qt::NoPen);
        painter.setBrush(fill);
        painter.drawRoundedRect(rect, radius, radius);
    }
    painter.restore();
}

void paintSpinner(QPainter &painter, const QRectF &box, const QColor &color) {
    painter.save();
    painter.setRenderHint(QPainter::Antialiasing);
    const double r = box.width() / 2 - 1.5;
    QColor faint = color;
    faint.setAlphaF(0.25);
    painter.setPen(QPen(faint, 2));
    painter.drawEllipse(box.center(), r, r);
    painter.setPen(QPen(color, 2, Qt::SolidLine, Qt::RoundCap));
    painter.drawArc(QRectF(box.center().x() - r, box.center().y() - r, 2 * r, 2 * r), 90 * 16, -90 * 16);
    painter.restore();
}

int textWidth(const QFont &font, const QString &value) { return QFontMetrics(font).horizontalAdvance(value); }

bool hovered(const QWidget *widget) { return widget->isEnabled() && widget->underMouse(); }
}

// ================================================================ shared painters
namespace Paint {
void focusRing(QPainter &p, const QRectF &r, double radius, const Colors &c) { paintFocusRing(p, r, radius, rgb(c.focus)); }

void control(QPainter &p, const QRectF &r, Fill fill, unsigned state, const Colors &c, double radius) {
    const bool disabled = state & Disabled, down = state & (Pressed | Checked), hover = state & Hover;
    QColor bg, border;
    switch (fill) {
    case Fill::Primary: bg = rgb(disabled ? c.border : down ? c.accentPressed : hover ? c.accentHover : c.accent); break;
    case Fill::Danger: bg = rgb(disabled ? c.border : (down || hover) ? c.dangerHover : c.dangerFill); break;
    case Fill::Secondary:
        bg = rgb(down ? c.controlPressed : hover ? c.controlHover : c.controlBg);
        border = rgb(disabled ? c.line : hover ? c.strokeStrong : c.border);
        break;
    case Fill::Subtle:
        if (down) bg = rgb(c.controlPressed);
        else if (hover) bg = rgb(c.controlHover);
        break;
    }
    radius=qMin(r.height()/2.,radius+2.);
    fillRounded(p, r, radius, bg, border);
    if (state & Focus) paintFocusRing(p, r, radius, rgb(c.focus));
}

void field(QPainter &p, const QRectF &r, unsigned state, const Colors &c, double radius) {
    const bool flat = state & (Disabled | ReadOnly);
    QColor border = rgb(flat ? c.line : (state & Error) ? c.danger : (state & Focus) ? c.focus : (state & Hover) ? c.textSub : c.strokeStrong);
    radius=qMin(r.height()/2.,radius+2.);
    fillRounded(p,r,radius,rgb((state & Focus) && !flat ? c.surface : c.surfaceSunken),border);
    if ((state & Focus) && !flat) paintFocusRing(p, r, radius, rgb((state & Error) ? c.danger : c.focus));
}

void checkBox(QPainter &p, const QRectF &box, Qt::CheckState check, unsigned state, const Colors &c) {
    const bool disabled = state & Disabled, on = check != Qt::Unchecked;
    QColor bg = rgb(disabled ? c.surfaceSunken : on ? c.accent : (state & Hover) ? c.controlHover : c.surface);
    QColor border = rgb(disabled ? c.border : on ? c.accent : (state & Hover) ? c.textSub : c.strokeStrong);
    if (on && !disabled) fillRounded(p, box, Tokens::radiusCheckbox, bg);
    else fillRounded(p, box, Tokens::radiusCheckbox, bg, border, 1.5);
    p.save();
    p.setRenderHint(QPainter::Antialiasing);
    p.setPen(QPen(rgb(disabled ? c.disabled : c.onAccent), 2, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
    const double s = box.width() / 18.0;
    p.translate(box.topLeft());
    p.scale(s, s);
    if (check == Qt::PartiallyChecked) p.drawLine(QPointF(5, 9), QPointF(13, 9));
    else if (on) {
        const QPointF tick[3] = {{4.5, 9.2}, {7.7, 12.4}, {13.7, 6.0}};
        p.drawPolyline(tick, 3);
    }
    p.restore();
    if (state & Focus) paintFocusRing(p, box.adjusted(-3, -3, 3, 3), Tokens::radiusCheckbox + 3, rgb(c.focus));
}

void radio(QPainter &p, const QRectF &box, bool on, unsigned state, const Colors &c) {
    const bool disabled = state & Disabled;
    p.save();
    p.setRenderHint(QPainter::Antialiasing);
    p.setPen(QPen(rgb(disabled ? c.border : on ? c.accent : (state & Hover) ? c.textSub : c.strokeStrong), 1.5));
    p.setBrush(rgb(disabled ? c.surfaceSunken : c.surface));
    const double r = box.width() / 2;
    p.drawEllipse(box.center(), r - 0.75, r - 0.75);
    if (on) {
        p.setPen(Qt::NoPen);
        p.setBrush(rgb(disabled ? c.disabled : c.accent));
        p.drawEllipse(box.center(), r * 0.45, r * 0.45);
    }
    if (state & Focus) {
        p.setBrush(Qt::NoBrush);
        p.setPen(QPen(rgb(c.focus), 2));
        p.drawEllipse(box.center(), r + 3, r + 3);
    }
    p.restore();
}

void switchTrack(QPainter &p, const QRectF &track, bool on, unsigned state, const Colors &c) {
    const bool hover = state & Hover;
    QColor color = rgb(on ? (hover ? c.accentHover : c.accent) : (hover ? c.textSub : c.strokeStrong));
    QColor knob = rgb(c.knob);
    if (state & Disabled) {
        if (on) { color.setAlphaF(0.45); knob.setAlphaF(0.8); }
        else { color = rgb(c.border); knob = rgb(c.surfaceSunken); }
    }
    fillRounded(p, track, track.height() / 2, color);
    p.save();
    p.setRenderHint(QPainter::Antialiasing);
    p.setPen(Qt::NoPen);
    p.setBrush(knob);
    const double r = track.height() / 2 - 2;
    p.drawEllipse(QPointF(on ? track.right() - r - 2 : track.left() + r + 2, track.center().y()), r, r);
    p.restore();
    if (state & Focus) paintFocusRing(p, track.adjusted(-2, -2, 2, 2), track.height() / 2 + 2, rgb(c.focus));
}

void scrollBar(QPainter &p, const QRectF &groove, const QRectF &slider, Qt::Orientation orientation, unsigned state, const Colors &c) {
    const bool active = state & (Hover | Pressed);
    if (active) fillRounded(p, groove, qMin(groove.width(), groove.height()) / 2, rgb(c.surfaceSunken));
    const double thickness = active ? Tokens::scrollbarHover : Tokens::scrollbarIdle;
    QRectF thumb = slider;
    if (orientation == Qt::Vertical) thumb = QRectF(groove.center().x() - thickness / 2, slider.top() + 2, thickness, slider.height() - 4);
    else thumb = QRectF(slider.left() + 2, groove.center().y() - thickness / 2, slider.width() - 4, thickness);
    fillRounded(p, thumb, thickness / 2, rgb((state & Pressed) ? c.textSub : active ? c.strokeStrong : c.border));
}

void slider(QPainter &p, const QRectF &groove, double ratio, Qt::Orientation orientation, unsigned state, const Colors &c) {
    const bool vertical = orientation == Qt::Vertical;
    const double length = vertical ? groove.height() - 18 : groove.width() - 18;
    const QPointF start = vertical ? QPointF(groove.center().x(), groove.bottom() - 9) : QPointF(groove.left() + 9, groove.center().y());
    const QRectF track = vertical ? QRectF(start.x() - 2, groove.top() + 9, 4, length) : QRectF(start.x(), start.y() - 2, length, 4);
    fillRounded(p, track, 2, rgb(c.track));
    const QRectF filled = vertical ? QRectF(track.left(), start.y() - length * ratio, 4, length * ratio) : QRectF(track.left(), track.top(), length * ratio, 4);
    fillRounded(p, filled, 2, rgb((state & Disabled) ? c.border : c.accent));
    const QPointF handle = vertical ? QPointF(start.x(), start.y() - length * ratio) : QPointF(start.x() + length * ratio, start.y());
    p.save();
    p.setRenderHint(QPainter::Antialiasing);
    p.setBrush(rgb(c.surface));
    p.setPen(QPen(rgb((state & Disabled) ? c.line : (state & (Hover | Pressed)) ? c.accent : c.strokeStrong), (state & Pressed) ? 2 : 1.5));
    p.drawEllipse(handle, 8, 8);
    if (state & Focus) {
        p.setBrush(Qt::NoBrush);
        p.setPen(QPen(rgb(c.focus), 2));
        p.drawEllipse(handle, 12, 12);
    }
    p.restore();
}

void progress(QPainter &p, const QRectF &groove, double ratio, double phase, Qt::Orientation orientation, const Colors &c, unsigned fill) {
    const bool vertical = orientation == Qt::Vertical;
    const double thickness = qMin<double>(6, vertical ? groove.width() : groove.height());
    const QRectF track = vertical ? QRectF(groove.center().x() - thickness / 2, groove.top(), thickness, groove.height())
                                  : QRectF(groove.left(), groove.center().y() - thickness / 2, groove.width(), thickness);
    fillRounded(p, track, thickness / 2, rgb(c.track));
    const QColor color = rgb(fill ? fill : c.accentDeco);
    if (ratio < 0) {
        p.save();
        p.setClipRect(track);
        const double len = (vertical ? track.height() : track.width()) * 0.3;
        const double at = (vertical ? track.height() : track.width()) * phase;
        fillRounded(p, vertical ? QRectF(track.left(), track.bottom() - at - len, thickness, len) : QRectF(track.left() + at, track.top(), len, thickness),
                    thickness / 2, color);
        p.restore();
        return;
    }
    if (ratio <= 0) return;
    const double len = qMax(thickness, (vertical ? track.height() : track.width()) * qMin(1.0, ratio));
    fillRounded(p, vertical ? QRectF(track.left(), track.bottom() - len, thickness, len) : QRectF(track.left(), track.top(), len, thickness), thickness / 2, color);
}

void row(QPainter &p, const QRectF &r, bool selected, bool hover, bool activeWindow, const Colors &c, double radius) {
    if (selected) {
        QColor color = rgb(c.selection);
        if (!activeWindow) color = rgb(c.rowHover);
        fillRounded(p, r, radius, color);
    } else if (hover) fillRounded(p, r, radius, rgb(c.rowHover));
}

void surface(QPainter &p, const QRectF &r, const Colors &c, double radius, bool raised) {
    fillRounded(p, r, radius, rgb(raised ? c.surfaceRaised : c.surface), rgb(c.border));
}

void tooltip(QPainter &p, const QRectF &r, const Colors &c) {
    fillRounded(p, r, Tokens::radiusTooltip, rgb(c.tooltipBg), rgb(c.tooltipBorder));
}
}

// ================================================================ buttons

Button::Button(const QString &label, Variant variant, const QString &iconName, Size size, QWidget *parent)
    : QPushButton(label, parent), variant_(variant), size_(size), icon_(iconName) {
    setAttribute(Qt::WA_Hover);
    setCursor(Qt::PointingHandCursor);
    setFont(roleFont(font(), Tokens::label, size == Size::Large ? 10.5 : 0));
    setSizePolicy(QSizePolicy::Fixed, QSizePolicy::Fixed);
    setAutoDefault(false);
}

void Button::setVariant(Variant variant) { variant_ = variant; update(); }
void Button::setIconName(const QString &name) { icon_ = name; updateGeometry(); update(); }

void Button::setBusy(bool busy) {
    busy_ = busy;
    setEnabled(!busy);
    update();
}

QSize Button::sizeHint() const {
    const int height = size_ == Size::Small ? Tokens::controlSmall : size_ == Size::Large ? Tokens::controlLarge : Tokens::controlHeight;
    const int pad = size_ == Size::Small ? 10 : size_ == Size::Large ? 18 : 14;
    const QString label = text();
    if (label.isEmpty()) return {height, height};
    const int iconWidth = (!icon_.isEmpty() || busy_) ? Tokens::iconInline + 6 : 0;
    return {qMax(72, textWidth(font(), label) + iconWidth + 2 * pad), height};
}

QSize Button::minimumSizeHint() const { return sizeHint(); }

bool Button::event(QEvent *event) {
    if (event->type() == QEvent::HoverEnter || event->type() == QEvent::HoverLeave) update();
    return QPushButton::event(event);
}

void Button::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    painter.setRenderHint(QPainter::Antialiasing);
    const auto &c = colors(this);
    const bool enabled = isEnabled() || busy_;
    const bool down = isDown() || isChecked();
    const bool hover = hovered(this);
    QColor fill, fg, border;
    switch (variant_) {
    case Variant::Primary:
        fill = rgb(!enabled ? c.border : down ? c.accentPressed : hover ? c.accentHover : c.accent);
        fg = rgb(enabled ? c.onAccent : c.disabled);
        break;
    case Variant::Danger:
        fill = rgb(!enabled ? c.border : (down || hover) ? c.dangerHover : c.dangerFill);
        fg = rgb(enabled ? c.onDanger : c.disabled);
        break;
    case Variant::Secondary:
        fill = rgb(down ? c.controlPressed : hover ? c.controlHover : c.controlBg);
        fg = rgb(enabled ? c.text : c.disabled);
        border = rgb(enabled ? c.border : c.line);
        break;
    case Variant::Subtle:
        if (down) fill = rgb(c.controlPressed);
        else if (hover) fill = rgb(c.controlHover);
        fg = rgb(enabled ? c.text : c.disabled);
        break;
    }
    if (busy_ && variant_ != Variant::Secondary && variant_ != Variant::Subtle) {
        // Busy keeps the variant's colors; it is not a disabled state.
        fill = rgb(variant_ == Variant::Danger ? c.dangerFill : c.accent);
        fg = rgb(variant_ == Variant::Danger ? c.onDanger : c.onAccent);
    }
    const QRectF box = rect();
    fillRounded(painter, box, Tokens::radiusControl, fill, border);
    if (keyboardFocus(this)) paintFocusRing(painter, box, Tokens::radiusControl, rgb(c.focus));
    const QString label = text();
    const int iconSize = Tokens::iconInline;
    const bool hasGlyph = busy_ || !icon_.isEmpty();
    const int labelWidth = label.isEmpty() ? 0 : textWidth(font(), label);
    const int content = (hasGlyph ? iconSize : 0) + (hasGlyph && !label.isEmpty() ? 6 : 0) + labelWidth;
    double x = (width() - content) / 2.0;
    const QRectF glyph(x, (height() - iconSize) / 2.0, iconSize, iconSize);
    if (busy_) paintSpinner(painter, glyph, fg);
    else if (!icon_.isEmpty()) paintIcon(painter, icon_, glyph, fg);
    if (hasGlyph) x += iconSize + (label.isEmpty() ? 0 : 6);
    if (!label.isEmpty()) {
        painter.setPen(fg);
        painter.setFont(font());
        painter.drawText(QRectF(x, 0, labelWidth + 1, height()), Qt::AlignVCenter | Qt::AlignLeft, label);
    }
}

IconButton::IconButton(const QString &iconName, const QString &label, QWidget *parent, int extent)
    : QToolButton(parent), icon_(iconName), extent_(extent) {
    setAttribute(Qt::WA_Hover);
    setCursor(Qt::PointingHandCursor);
    setToolTip(label);
    setAccessibleName(label);
    setAutoRaise(true);
    setFocusPolicy(Qt::StrongFocus);
    setSizePolicy(QSizePolicy::Fixed, QSizePolicy::Fixed);
}

void IconButton::setIconName(const QString &name) { icon_ = name; update(); }
QSize IconButton::sizeHint() const { return {extent_, extent_}; }

void IconButton::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    const auto &c = colors(this);
    QColor fill;
    if (isDown()) fill = rgb(c.controlPressed);
    else if (isChecked()) fill = rgb(c.selection);
    else if (hovered(this)) fill = rgb(c.controlHover);
    fillRounded(painter, rect(), Tokens::radiusControl, fill);
    const int glyph = extent_ >= 32 ? Tokens::iconToolbar : Tokens::iconInline;
    const QColor fg = rgb(!isEnabled() ? c.disabled : isChecked() ? c.accent : c.iconBase);
    paintIcon(painter, icon_, QRectF((width() - glyph) / 2.0, (height() - glyph) / 2.0, glyph, glyph), fg);
    if (keyboardFocus(this)) paintFocusRing(painter, rect(), Tokens::radiusControl, rgb(c.focus));
}

Switch::Switch(QWidget *parent) : QAbstractButton(parent) {
    setCheckable(true);
    setAttribute(Qt::WA_Hover);
    setCursor(Qt::PointingHandCursor);
    setFocusPolicy(Qt::StrongFocus);
    setSizePolicy(QSizePolicy::Fixed, QSizePolicy::Fixed);
}

QSize Switch::sizeHint() const { return {40, 24}; }
void Switch::setBusy(bool busy) { busy_ = busy; setEnabled(!busy); update(); }

bool Switch::event(QEvent *event) {
    if (event->type() == QEvent::HoverEnter || event->type() == QEvent::HoverLeave) update();
    return QAbstractButton::event(event);
}

void Switch::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    painter.setRenderHint(QPainter::Antialiasing);
    const auto &c = colors(this);
    const QRectF track((width() - 36) / 2.0, (height() - 20) / 2.0, 36, 20);
    const bool on = isChecked();
    QColor trackColor = rgb(on ? (hovered(this) ? c.accentHover : c.accent) : (hovered(this) ? c.textSub : c.strokeStrong));
    QColor knob = rgb(c.knob);
    if (!isEnabled() && !busy_) {
        if (on) { trackColor = rgb(c.accent); trackColor.setAlphaF(0.45); knob.setAlphaF(0.8); }
        else { trackColor = rgb(c.border); knob = rgb(c.surfaceSunken); }
    }
    fillRounded(painter, track, 10, trackColor);
    const QPointF centre(track.left() + (on ? 26 : 10), track.center().y());
    painter.setPen(Qt::NoPen);
    painter.setBrush(knob);
    painter.drawEllipse(centre, 8, 8);
    if (busy_) paintSpinner(painter, QRectF(centre.x() - 6, centre.y() - 6, 12, 12), rgb(on ? c.accent : c.strokeStrong));
    if (keyboardFocus(this)) paintFocusRing(painter, track.adjusted(-2, -2, 2, 2), 12, rgb(c.focus));
}

// ---------------------------------------------------------------- segmented
class SegmentButton final : public QAbstractButton {
public:
    SegmentButton(const QString &label, int index, Segmented *owner) : QAbstractButton(owner), index_(index), owner_(owner) {
        setText(label);
        setAccessibleName(label);
        setCheckable(true);
        setAttribute(Qt::WA_Hover);
        setCursor(Qt::PointingHandCursor);
        setFocusPolicy(Qt::StrongFocus);
        setFont(roleFont(font(), Tokens::label));
        setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Fixed);
        connect(this, &QAbstractButton::clicked, this, [this] { owner_->activate(index_, true); });
    }
    QSize sizeHint() const override {
        QFont strong = font();
        strong.setWeight(QFont::DemiBold);
        return {textWidth(strong, text()) + 24, Tokens::controlHeight - 4};
    }
protected:
    bool event(QEvent *event) override {
        if (event->type() == QEvent::HoverEnter || event->type() == QEvent::HoverLeave) update();
        return QAbstractButton::event(event);
    }
    void keyPressEvent(QKeyEvent *event) override {
        int step = event->key() == Qt::Key_Left ? -1 : event->key() == Qt::Key_Right ? 1 : 0;
        if (layoutDirection() == Qt::RightToLeft) step = -step;
        if (!step) return QAbstractButton::keyPressEvent(event);
        for (int next = index_ + step; next >= 0 && next < owner_->buttons_.size(); next += step) {
            if (owner_->buttons_[next]->isEnabled()) {
                owner_->buttons_[next]->setFocus(Qt::TabFocusReason);
                owner_->activate(next, true);
                break;
            }
        }
    }
    void paintEvent(QPaintEvent *) override {
        QPainter painter(this);
        const auto &c = colors(this);
        const bool selected = isChecked();
        if (selected) fillRounded(painter, rect(), Tokens::radiusControl, rgb(c.accent));
        else if (hovered(this)) fillRounded(painter, rect(), Tokens::radiusMenuItem, rgb(c.rowHover));
        QFont labelFont = font();
        labelFont.setWeight(selected ? QFont::DemiBold : QFont::Medium);
        painter.setFont(labelFont);
        painter.setPen(rgb(!isEnabled() ? c.disabled : selected ? c.onAccent : c.textSub));
        painter.drawText(rect(), Qt::AlignCenter, text());
        if (keyboardFocus(this)) paintFocusRing(painter, rect(), Tokens::radiusMenuItem, rgb(c.focus));
    }
private:
    int index_;
    Segmented *owner_;
};

Segmented::Segmented(const QStringList &items, QWidget *parent) : QWidget(parent) {
    auto *row = new QHBoxLayout(this);
    row->setContentsMargins(2, 2, 2, 2);
    row->setSpacing(0);
    for (int i = 0; i < items.size(); ++i) {
        auto *button = new SegmentButton(items[i], i, this);
        buttons_.append(button);
        row->addWidget(button);
    }
    setSizePolicy(QSizePolicy::Preferred, QSizePolicy::Fixed);
    setFixedHeight(Tokens::controlHeight);
    activate(0, false);
}

void Segmented::activate(int index, bool notify) {
    if (index < 0 || index >= buttons_.size()) return;
    const bool changed = current_ != index;
    current_ = index;
    for (int i = 0; i < buttons_.size(); ++i) {
        buttons_[i]->setChecked(i == index);
        buttons_[i]->setFocusPolicy(i == index ? Qt::StrongFocus : Qt::ClickFocus);
    }
    if (changed && notify && onChanged) onChanged(index);
}

void Segmented::setCurrentIndex(int index) { activate(index, false); }
void Segmented::setItemEnabled(int index, bool enabled) {
    if (index >= 0 && index < buttons_.size()) buttons_[index]->setEnabled(enabled);
}

void Segmented::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    const auto &c = colors(this);
    fillRounded(painter, rect(), Tokens::radiusControl, rgb(c.surfaceSunken), rgb(c.border));
}

// ---------------------------------------------------------------- dropdown
Dropdown::Dropdown(QWidget *parent) : QComboBox(parent) {
    setAttribute(Qt::WA_Hover);
    setCursor(Qt::PointingHandCursor);
    setFont(roleFont(font(), Tokens::body));
    setSizePolicy(QSizePolicy::Preferred, QSizePolicy::Fixed);
    setFixedHeight(Tokens::controlHeight);
}

QSize Dropdown::sizeHint() const {
    int widest = 120;
    for (int i = 0; i < count(); ++i) widest = qMax(widest, textWidth(font(), itemText(i)));
    return {widest + 10 + 36, Tokens::controlHeight};
}

void Dropdown::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    const auto &c = colors(this);
    const bool enabled = isEnabled();
    const bool open = view() && view()->isVisible();
    QColor fill = rgb(!enabled ? c.surfaceSunken : hovered(this) ? c.controlHover : c.controlBg);
    QColor border = rgb(!enabled ? c.line : open ? c.focus : c.strokeStrong);
    fillRounded(painter, rect(), Tokens::radiusControl, fill, border);
    painter.setFont(font());
    painter.setPen(rgb(enabled ? c.text : c.disabled));
    const QRect textBox = rect().adjusted(10, 0, -34, 0);
    painter.drawText(textBox, Qt::AlignVCenter | Qt::AlignLeft,
                     QFontMetrics(font()).elidedText(currentText(), Qt::ElideRight, textBox.width()));
    paintIcon(painter, open ? QStringLiteral("chevron-up") : QStringLiteral("chevron-down"),
              QRectF(width() - 26, (height() - 16) / 2.0, 16, 16), rgb(enabled ? c.textSub : c.disabled));
    if (keyboardFocus(this)) paintFocusRing(painter, rect(), Tokens::radiusControl, rgb(c.focus));
}

// ---------------------------------------------------------------- slider
Slider::Slider(QWidget *parent) : QSlider(Qt::Horizontal, parent) {
    setAttribute(Qt::WA_Hover);
    setCursor(Qt::PointingHandCursor);
    setFocusPolicy(Qt::StrongFocus);
    setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Fixed);
    setFixedHeight(28);
}

QSize Slider::sizeHint() const { return {220, 28}; }

void Slider::setFromPosition(double x) {
    const double span = qMax(1, width() - 18);
    const double ratio = qBound(0.0, (x - 9) / span, 1.0);
    setValue(minimum() + qRound(ratio * (maximum() - minimum())));
}

void Slider::mousePressEvent(QMouseEvent *event) {
    if (event->button() != Qt::LeftButton) return QSlider::mousePressEvent(event);
    dragging_ = true;
    setSliderDown(true);
    setFromPosition(event->position().x());
    update();
}

void Slider::mouseMoveEvent(QMouseEvent *event) {
    if (dragging_) setFromPosition(event->position().x());
}

void Slider::mouseReleaseEvent(QMouseEvent *event) {
    if (!dragging_) return QSlider::mouseReleaseEvent(event);
    dragging_ = false;
    setSliderDown(false);
    update();
}

void Slider::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    painter.setRenderHint(QPainter::Antialiasing);
    const auto &c = colors(this);
    const double cy = height() / 2.0;
    const double left = 9, span = qMax(1, width() - 18);
    const double ratio = maximum() > minimum() ? double(value() - minimum()) / (maximum() - minimum()) : 0;
    fillRounded(painter, QRectF(left, cy - 2, span, 4), 2, rgb(c.track));
    fillRounded(painter, QRectF(left, cy - 2, span * ratio, 4), 2, rgb(isEnabled() ? c.accent : c.border));
    const QPointF handle(left + span * ratio, cy);
    const bool active = dragging_ || hovered(this);
    painter.setBrush(rgb(c.surface));
    painter.setPen(QPen(rgb(!isEnabled() ? c.line : active ? c.accent : c.strokeStrong), dragging_ ? 2 : 1.5));
    painter.drawEllipse(handle, dragging_ ? 9 : 8, dragging_ ? 9 : 8);
    if (keyboardFocus(this)) {
        painter.setBrush(Qt::NoBrush);
        painter.setPen(QPen(rgb(c.focus), 2));
        painter.drawEllipse(handle, 12, 12);
    }
}

// ---------------------------------------------------------------- tabs
class TabButton final : public QAbstractButton {
public:
    TabButton(const QString &label, int index, Tabs *owner) : QAbstractButton(owner), index_(index), owner_(owner) {
        setText(label);
        setAccessibleName(label);
        setCheckable(true);
        setAttribute(Qt::WA_Hover);
        setCursor(Qt::PointingHandCursor);
        setFocusPolicy(Qt::StrongFocus);
        setFont(roleFont(font(), Tokens::label));
        connect(this, &QAbstractButton::clicked, this, [this] { owner_->setCurrentIndex(index_); if (owner_->onChanged) owner_->onChanged(index_); });
    }
    QSize sizeHint() const override {
        QFont strong = font();
        strong.setWeight(QFont::DemiBold);
        return {textWidth(strong, text()) + 24, 36};
    }
protected:
    bool event(QEvent *event) override {
        if (event->type() == QEvent::HoverEnter || event->type() == QEvent::HoverLeave) update();
        return QAbstractButton::event(event);
    }
    void keyPressEvent(QKeyEvent *event) override {
        const int step = event->key() == Qt::Key_Left ? -1 : event->key() == Qt::Key_Right ? 1 : 0;
        const int next = index_ + step;
        if (!step || next < 0 || next >= owner_->buttons_.size()) return QAbstractButton::keyPressEvent(event);
        owner_->buttons_[next]->setFocus(Qt::TabFocusReason);
        owner_->buttons_[next]->click();
    }
    void paintEvent(QPaintEvent *) override {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        const auto &c = colors(this);
        const bool selected = isChecked();
        const bool hover = hovered(this);
        if (hover && !selected) {
            QPainterPath shape;
            shape.addRoundedRect(QRectF(0, 0, width(), height() + 8), 6, 6);
            painter.fillPath(shape.intersected([&] { QPainterPath clip; clip.addRect(QRectF(0, 0, width(), height() - 1)); return clip; }()), rgb(c.rowHover));
        }
        QFont labelFont = font();
        labelFont.setWeight(selected ? QFont::DemiBold : QFont::Medium);
        painter.setFont(labelFont);
        painter.setPen(rgb(!isEnabled() ? c.disabled : (selected || hover) ? c.text : c.textSub));
        painter.drawText(QRectF(0, 0, width(), height() - 2), Qt::AlignCenter, text());
        if (selected) fillRounded(painter, QRectF(8, height() - 2, width() - 16, 2), 1, rgb(c.accentDeco));
        if (keyboardFocus(this)) paintFocusRing(painter, QRectF(2, 3, width() - 4, height() - 6), 6, rgb(c.focus));
    }
private:
    int index_;
    Tabs *owner_;
};

Tabs::Tabs(const QStringList &items, QWidget *parent) : QWidget(parent) {
    auto *row = new QHBoxLayout(this);
    row->setContentsMargins(0, 0, 0, 0);
    row->setSpacing(4);
    for (int i = 0; i < items.size(); ++i) {
        auto *button = new TabButton(items[i], i, this);
        buttons_.append(button);
        row->addWidget(button);
    }
    row->addStretch();
    setFixedHeight(36);
    setCurrentIndex(0);
}

void Tabs::setCurrentIndex(int index) {
    current_ = index;
    for (int i = 0; i < buttons_.size(); ++i) {
        buttons_[i]->setChecked(i == index);
        buttons_[i]->setFocusPolicy(i == index ? Qt::StrongFocus : Qt::ClickFocus);
    }
}

void Tabs::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    const auto &c=colors(this);
    painter.fillRect(QRectF(0,height()-1,width(),1),rgb(c.line));
    fillRounded(painter,QRectF(0,height()-3,32,3),1.5,rgb(c.accentDeco));
}

// ---------------------------------------------------------------- progress
ProgressBar::ProgressBar(QWidget *parent, Tone tone, int thickness) : QProgressBar(parent), tone_(tone), thickness_(thickness) {
    setTextVisible(false);
    setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Fixed);
    setFixedHeight(thickness);
}

QSize ProgressBar::sizeHint() const { return {160, thickness_}; }
QSize ProgressBar::minimumSizeHint() const { return {32, thickness_}; }

void ProgressBar::showEvent(QShowEvent *event) {
    QProgressBar::showEvent(event);
    if (maximum() == minimum() && !reduceMotion() && style()->styleHint(QStyle::SH_Widget_Animation_Duration, nullptr, this) != 0) {
        if (!timer_) {
            timer_ = new QTimer(this);
            connect(timer_, &QTimer::timeout, this, [this] { phase_ += 0.02; if (phase_ > 1) phase_ = -0.3; update(); });
        }
        timer_->start(40);
    }
}

void ProgressBar::hideEvent(QHideEvent *event) {
    if (timer_) timer_->stop();
    QProgressBar::hideEvent(event);
}

void ProgressBar::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    const auto &c = colors(this);
    const double r = thickness_ / 2.0;
    const QRectF track(0, (height() - thickness_) / 2.0, width(), thickness_);
    fillRounded(painter, track, r, rgb(c.track));
    QColor fill = tone_ == Tone::Accent ? rgb(c.accentDeco) : tone_ == Tone::Neutral ? rgb(c.textSub) : toneForeground(this, tone_);
    if (maximum() == minimum()) {
        painter.save();
        painter.setClipRect(track);
        fillRounded(painter, QRectF(track.width() * phase_, track.top(), track.width() * 0.3, thickness_), r, fill);
        painter.restore();
        return;
    }
    const double ratio = double(value() - minimum()) / (maximum() - minimum());
    if (ratio > 0) fillRounded(painter, QRectF(0, track.top(), qMax<double>(thickness_, track.width() * ratio), thickness_), r, fill);
}

// ================================================================ display

Tag::Tag(const QString &label, Tone tone, QWidget *parent) : QWidget(parent), label_(label), tone_(tone) {
    setFont(roleFont(font(), Tokens::caption));
    QFont strong = font();
    strong.setWeight(QFont::DemiBold);
    setFont(strong);
    setAccessibleName(label);
    setSizePolicy(QSizePolicy::Fixed, QSizePolicy::Fixed);
}

void Tag::setLabel(const QString &label) { label_ = label; setAccessibleName(label); updateGeometry(); update(); }
QSize Tag::sizeHint() const { return {textWidth(font(), label_) + 16, 20}; }

void Tag::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    const QRectF box(0, (height() - 20) / 2.0, width(), 20);
    fillRounded(painter, box, 10, toneBackground(this, tone_));
    painter.setFont(font());
    painter.setPen(toneForeground(this, tone_));
    painter.drawText(box, Qt::AlignCenter, label_);
}

namespace {
QString toneIcon(Tone tone) {
    switch (tone) {
    case Tone::Success: return QStringLiteral("success");
    case Tone::Warning: return QStringLiteral("warning");
    case Tone::Danger: return QStringLiteral("error");
    default: return QStringLiteral("info");
    }
}

// Circle with a line icon, used by empty/unsupported/error states.
class IconBadge final : public QWidget {
public:
    IconBadge(const QString &iconName, int glyph, bool warning, QWidget *parent = nullptr)
        : QWidget(parent), icon_(iconName), glyph_(glyph), warning_(warning) {
        setFixedSize(glyph + 24, glyph + 24);
    }
protected:
    void paintEvent(QPaintEvent *) override {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        const auto &c = colors(this);
        painter.setPen(Qt::NoPen);
        painter.setBrush(rgb(c.surfaceSunken));
        painter.drawEllipse(rect());
        paintIcon(painter, icon_, QRectF(12, 12, glyph_, glyph_), rgb(warning_ ? c.warning : c.iconBase), glyph_ >= 32 ? 1.6 : 1.8);
    }
private:
    QString icon_;
    int glyph_;
    bool warning_;
};
}

InfoBar::InfoBar(Tone tone, const QString &title, const QString &body, QWidget *parent) : QFrame(parent), tone_(tone) {
    row_ = new QHBoxLayout(this);
    row_->setContentsMargins(40, 12, 14, 12);
    row_->setSpacing(12);
    auto *column = new QVBoxLayout;
    column->setSpacing(2);
    title_ = inkLabel(title, Tokens::bodyStrong, ToneLabel::Ink::Text);
    body_ = inkLabel(body, Tokens::small, ToneLabel::Ink::Sub);
    body_->setVisible(!body.isEmpty());
    column->addWidget(title_);
    column->addWidget(body_);
    row_->addLayout(column, 1);
    setAccessibleName(title);
    setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Maximum);
}

void InfoBar::setMessage(Tone tone, const QString &title, const QString &body) {
    tone_ = tone;
    title_->setText(title);
    body_->setText(body);
    body_->setVisible(!body.isEmpty());
    setAccessibleName(title);
    update();
}

Button *InfoBar::addAction(const QString &label) {
    auto *button = new Button(label, Button::Variant::Secondary, {}, Button::Size::Small);
    row_->addWidget(button, 0, Qt::AlignVCenter);
    return button;
}

void InfoBar::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    const auto &c = colors(this);
    fillRounded(painter, rect(), Tokens::radiusControl, tone_ == Tone::Neutral ? rgb(c.surfaceSunken) : toneBackground(this, tone_));
    const QColor ink = tone_ == Tone::Accent || tone_ == Tone::Neutral ? rgb(c.accent) : toneForeground(this, tone_);
    paintIcon(painter, toneIcon(tone_), QRectF(14, title_->geometry().center().y() - 8, 16, 16), ink, 2);
}

// ---------------------------------------------------------------- card
Card::Card(const QString &title, const QString &subtitle, QWidget *parent) : QFrame(parent) {
    outer_ = new QVBoxLayout(this);
    outer_->setContentsMargins(20,18,20,18);
    outer_->setSpacing(14);
    if (!title.isEmpty()) {
        header_ = new QHBoxLayout;
        header_->setSpacing(8);
        auto *titles = new QVBoxLayout;
        titles->setSpacing(4);
        auto *heading = inkLabel(title, Tokens::title, ToneLabel::Ink::Text);
        heading->setWordWrap(true);
        titles->addWidget(heading);
        if (!subtitle.isEmpty()) titles->addWidget(inkLabel(subtitle, Tokens::small, ToneLabel::Ink::Sub));
        header_->addLayout(titles, 1);
        outer_->addLayout(header_);
        setAccessibleName(title);
    }
    body_ = new QVBoxLayout;
    body_->setSpacing(Tokens::controlGap);
    outer_->addLayout(body_);
    setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Maximum);
}

void Card::addTrailing(QWidget *widget) {
    if (header_) header_->addWidget(widget, 0, Qt::AlignTop);
}

void Card::addRow(QWidget *row) {
    if (auto *previous = dynamic_cast<SettingRow *>(lastRow_)) previous->setDivider(true);
    body_->setSpacing(0);
    body_->addWidget(row);
    lastRow_ = row;
}

void Card::setInset(bool inset) {
    inset_ = inset;
    outer_->setContentsMargins(inset ? 12 : 16, inset ? 12 : 14, inset ? 12 : 16, inset ? 12 : 16);
    update();
}

void Card::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    const auto &c = colors(this);
    if (inset_) {
        fillRounded(painter, rect(), Tokens::radiusControl, rgb(c.surfaceSunken));
        return;
    }
    fillRounded(painter, rect(), Tokens::radiusCard+3, rgb(c.surface), rgb(selected_ ? c.accent : c.line), selected_ ? 1.5 : 1);
}

SettingRow::SettingRow(const QString &title, const QString &description, QWidget *control, QWidget *parent) : QWidget(parent) {
    row_ = new QBoxLayout(QBoxLayout::LeftToRight, this);
    // Compact screens may stack the value under its label; the layout's
    // horizontal minimum must not prevent reaching the responsive breakpoint.
    row_->setSizeConstraint(QLayout::SetNoConstraint);
    row_->setContentsMargins(0, 8, 0, 8);
    row_->setSpacing(16);
    auto *column = new QVBoxLayout;
    column->setSpacing(2);
    title_ = inkLabel(title, Tokens::label, ToneLabel::Ink::Text);
    description_ = inkLabel(description, Tokens::small, ToneLabel::Ink::Sub);
    description_->setVisible(!description.isEmpty());
    column->addStretch();
    column->addWidget(title_);
    column->addWidget(description_);
    column->addStretch();
    row_->addLayout(column, 1);
    setMinimumHeight(description.isEmpty() ? 44 : 56);
    setAccessibleName(title);
    if (control) setControl(control);
}

void SettingRow::setControl(QWidget *control) {
    if (control_) { row_->removeWidget(control_); control_->deleteLater(); }
    control_ = control;
    if (control) {
        row_->addWidget(control, 0, row_->direction() == QBoxLayout::TopToBottom
                        ? Qt::Alignment(Qt::AlignLeft) : Qt::AlignVCenter | Qt::AlignRight);
        if (control->accessibleName().isEmpty()) control->setAccessibleName(title_->text());
    }
    updateLayout();
}

void SettingRow::resizeEvent(QResizeEvent *event) {
    QWidget::resizeEvent(event);
    updateLayout();
}

void SettingRow::updateLayout() {
    const int controlWidth = control_ ? qMax(control_->minimumWidth(), control_->minimumSizeHint().width()) : 0;
    const bool stacked = control_ && width() < qMax(360, controlWidth + 180);
    const auto direction = stacked ? QBoxLayout::TopToBottom : QBoxLayout::LeftToRight;
    if (row_->direction() != direction) {
        row_->setDirection(direction);
        row_->setSpacing(stacked ? 8 : 16);
        if (control_) row_->setAlignment(control_, stacked ? Qt::Alignment(Qt::AlignLeft) : Qt::AlignVCenter | Qt::AlignRight);
        updateGeometry();
    }
    const int normalHeight = description_->isHidden() ? 44 : 56;
    const int extra = stacked && control_ ? qMax(control_->minimumHeight(), control_->sizeHint().height()) : 0;
    const int desiredHeight = normalHeight + (stacked ? extra + 8 : 0);
    if (minimumHeight() != desiredHeight) setMinimumHeight(desiredHeight);
}

void SettingRow::setDescription(const QString &description) {
    description_->setText(description);
    description_->setVisible(!description.isEmpty());
    updateLayout();
}

void SettingRow::paintEvent(QPaintEvent *) {
    if (!divider_) return;
    QPainter painter(this);
    painter.fillRect(QRectF(0, height() - 1, width(), 1), rgb(colors(this).line));
}

StatTile::StatTile(const QString &label, QWidget *parent) : Card({}, {}, parent) {
    outer_->setContentsMargins(16, 14, 16, 14);
    body_->setSpacing(4);
    auto *caption = inkLabel(label, Tokens::small, ToneLabel::Ink::Sub);
    QFont medium = caption->font();
    medium.setWeight(QFont::Medium);
    caption->setFont(medium);
    body_->addWidget(caption);
    auto *valueRow = new QHBoxLayout;
    valueRow->setSpacing(4);
    value_ = inkLabel(QStringLiteral("—"), Tokens::metric, ToneLabel::Ink::Text);
    value_->setWordWrap(false);
    unit_ = inkLabel({}, Tokens::body, ToneLabel::Ink::Sub);
    unit_->setWordWrap(false);
    valueRow->addWidget(value_, 0, Qt::AlignBaseline);
    valueRow->addWidget(unit_, 0, Qt::AlignBaseline);
    valueRow->addStretch();
    body_->addLayout(valueRow);
    sub_ = inkLabel({}, Tokens::small, ToneLabel::Ink::Sub);
    body_->addWidget(sub_);
    body_->addStretch();
    setAccessibleName(label);
    setMinimumHeight(104);
    setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Fixed);
}

void StatTile::setValue(const QString &value, const QString &unit, const QString &sub, Tone subTone) {
    value_->setText(value);
    unit_->setText(unit);
    unit_->setVisible(!unit.isEmpty());
    sub_->setText(sub);
    static_cast<ToneLabel *>(sub_)->setInk(inkForTone(subTone));
    setAccessibleDescription(value + QLatin1Char(' ') + unit + QLatin1Char(' ') + sub);
}

PropertyList::PropertyList(QWidget *parent, int keyWidth) : QWidget(parent) {
    grid_ = new QGridLayout(this);
    grid_->setContentsMargins(0, 0, 0, 0);
    grid_->setHorizontalSpacing(12);
    grid_->setVerticalSpacing(14);
    grid_->setColumnMinimumWidth(0, keyWidth - 12);
    grid_->setColumnStretch(1, 1);
}

void PropertyList::addRow(const QString &key, const QString &value, const QString &tag, Tone tone) {
    auto *keyLabel = inkLabel(key, Tokens::body, ToneLabel::Ink::Sub);
    auto *valueLabel = inkLabel(value, Tokens::body, ToneLabel::Ink::Text);
    valueLabel->setTextInteractionFlags(Qt::TextSelectableByMouse);
    keyLabel->setAlignment(Qt::AlignLeft | Qt::AlignTop);
    grid_->addWidget(keyLabel, rows_, 0, Qt::AlignTop);
    if (tag.isEmpty()) grid_->addWidget(valueLabel, rows_, 1);
    else {
        auto *box = new QWidget;
        auto *row = new QHBoxLayout(box);
        row->setContentsMargins(0, 0, 0, 0);
        row->setSpacing(8);
        row->addWidget(valueLabel);
        row->addWidget(new Tag(tag, tone));
        row->addStretch();
        grid_->addWidget(box, rows_, 1);
    }
    ++rows_;
}

void PropertyList::clear() {
    while (auto *item = grid_->takeAt(0)) {
        delete item->widget();
        delete item;
    }
    rows_ = 0;
}

StateView::StateView(Kind kind, const QString &title, const QString &body, bool inlineLayout, QWidget *parent)
    : QWidget(parent), kind_(kind), inline_(inlineLayout) {
    const QString iconName = kind == Kind::Empty ? QStringLiteral("folder") : kind == Kind::Error ? QStringLiteral("warning")
                           : kind == Kind::Permission ? QStringLiteral("lock") : QStringLiteral("info");
    if (kind == Kind::Loading) {
        auto *bar = new ProgressBar(nullptr, Tone::Accent, 6);
        bar->setRange(0, 0);
        bar->setFixedWidth(inlineLayout ? 120 : 160);
        badge_ = bar;
    } else {
        badge_ = new IconBadge(iconName, inlineLayout ? 20 : 48, kind == Kind::Error);
    }
    auto *heading = inkLabel(title, inlineLayout ? Tokens::bodyStrong : Tokens::title, ToneLabel::Ink::Text);
    auto *detail = inkLabel(body, inlineLayout ? Tokens::small : Tokens::body, ToneLabel::Ink::Sub);
    detail->setVisible(!body.isEmpty());
    setAccessibleName(title);
    setAccessibleDescription(body);
    if (inlineLayout) {
        auto *row = new QHBoxLayout(this);
        row->setContentsMargins(0, 4, 0, 4);
        row->setSpacing(16);
        row->addWidget(badge_, 0, Qt::AlignVCenter);
        auto *column = new QVBoxLayout;
        column->setSpacing(2);
        column->addWidget(heading);
        column->addWidget(detail);
        row->addLayout(column, 1);
        actions_ = new QHBoxLayout;
        actions_->setSpacing(8);
        row->addLayout(actions_);
    } else {
        auto *column = new QVBoxLayout(this);
        column->setContentsMargins(24, 32, 24, 32);
        column->setSpacing(0);
        column->addStretch();
        column->addWidget(badge_, 0, Qt::AlignHCenter);
        column->addSpacing(kind == Kind::Loading ? 16 : 18);
        heading->setAlignment(Qt::AlignHCenter);
        detail->setAlignment(Qt::AlignHCenter);
        column->addWidget(heading);
        column->addSpacing(6);
        column->addWidget(detail);
        actions_ = new QHBoxLayout;
        actions_->setSpacing(8);
        actions_->addStretch();
        column->addSpacing(20);
        column->addLayout(actions_);
        column->addStretch();
    }
}

Button *StateView::addAction(const QString &label, Button::Variant variant) {
    auto *button = new Button(label, variant);
    if (inline_) actions_->addWidget(button, 0, Qt::AlignVCenter);
    else {
        actions_->addWidget(button);
        if (actions_->count() == 2) actions_->addStretch();
        else {
            auto *last = actions_->takeAt(actions_->count() - 2);
            actions_->addItem(last);
        }
    }
    return button;
}

void StateView::paintEvent(QPaintEvent *) {}

PermissionGate::PermissionGate(const QString &textValue, const QString &action, QWidget *parent) : QFrame(parent) {
    auto *row = new QHBoxLayout(this);
    row->setContentsMargins(40, 8, 8, 8);
    row->setSpacing(12);
    row->addWidget(inkLabel(textValue, Tokens::body, ToneLabel::Ink::Text), 1);
    button_ = new Button(action, Button::Variant::Secondary, QStringLiteral("lock"), Button::Size::Small);
    row->addWidget(button_);
    setAccessibleName(textValue);
}

void PermissionGate::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    const auto &c = colors(this);
    fillRounded(painter, rect(), Tokens::radiusControl, rgb(c.surfaceSunken));
    paintIcon(painter, QStringLiteral("lock"), QRectF(14, (height() - 16) / 2.0, 16, 16), rgb(c.iconBase));
}

// ================================================================ dialogs
namespace {
class Dialog final : public QDialog {
public:
    Dialog(QWidget *parent, DialogKind kind) : QDialog(parent), kind_(kind) {}
protected:
    void paintEvent(QPaintEvent *) override {
        QPainter painter(this);
        const auto &c = colors(this);
        painter.fillRect(rect(), rgb(c.surface));
        const bool danger = kind_ == DialogKind::Destructive || kind_ == DialogKind::Error;
        const QString name = kind_ == DialogKind::Confirm ? QStringLiteral("info") : kind_ == DialogKind::Destructive ? QStringLiteral("warning")
                           : kind_ == DialogKind::Error ? QStringLiteral("error") : QStringLiteral("shield");
        paintIcon(painter, name, QRectF(24, 24, 32, 32), rgb(danger ? c.danger : c.accent), 1.8);
    }
private:
    DialogKind kind_;
};
}

bool ask(QWidget *parent, DialogKind kind, const QString &title, const QString &body, const QString &acceptLabel, const QString &cancelLabel) {
    Dialog dialog(parent, kind);
    dialog.setWindowTitle(parent && parent->window() ? parent->window()->windowTitle() : title);
    if (parent) dialog.setPalette(parent->palette());
    auto *column = new QVBoxLayout(&dialog);
    column->setContentsMargins(24, 24 + 32 + 12, 24, 24);
    column->setSpacing(0);
    auto *heading = text(title, Tokens::title);
    auto *detail = note(body, Tokens::body);
    detail->setTextInteractionFlags(Qt::TextSelectableByMouse);
    column->addWidget(heading);
    column->addSpacing(8);
    column->addWidget(detail);
    column->addSpacing(24);
    auto *row = new QHBoxLayout;
    row->setSpacing(8);
    row->addStretch();
    auto *cancel = new Button(cancelLabel, Button::Variant::Secondary);
    const bool destructive = kind == DialogKind::Destructive;
    auto *accept = new Button(acceptLabel, destructive ? Button::Variant::Danger : Button::Variant::Primary);
    row->addWidget(cancel);
    row->addWidget(accept);
    column->addLayout(row);
    QObject::connect(cancel, &QPushButton::clicked, &dialog, &QDialog::reject);
    QObject::connect(accept, &QPushButton::clicked, &dialog, &QDialog::accept);
    dialog.setAccessibleName(title);
    dialog.setAccessibleDescription(body);
    dialog.setFixedWidth(Tokens::dialogDefault);
    (destructive ? cancel : accept)->setFocus();
    (destructive ? cancel : accept)->setDefault(true);
    return dialog.exec() == QDialog::Accepted;
}

// ================================================================ navigation

PageHeader::PageHeader(const QString &title, const QString &subtitle, QWidget *parent) : QWidget(parent) {
    auto *row = new QHBoxLayout(this);
    row->setContentsMargins(0, 0, 0, 12);
    row->setSpacing(16);
    auto *titles = new QVBoxLayout;
    titles->setSpacing(4);
    title_ = inkLabel(title, Tokens::pageTitle, ToneLabel::Ink::Text);
    title_->setWordWrap(true);
    title_->setAccessibleName(title);
    subtitle_ = inkLabel(subtitle, Tokens::body, ToneLabel::Ink::Sub);
    subtitle_->setWordWrap(true);
    subtitle_->setVisible(!subtitle.isEmpty());
    titles->addWidget(title_);
    titles->addWidget(subtitle_);
    row->addLayout(titles, 1);
    actions_ = new QHBoxLayout;
    actions_->setSpacing(8);
    actions_->setAlignment(Qt::AlignTop);
    row->addLayout(actions_);
    setMinimumHeight(46);
    setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Maximum);
}

void PageHeader::addAction(QWidget *widget) { actions_->addWidget(widget, 0, Qt::AlignTop); }

void PageHeader::setTitle(const QString &title, const QString &subtitle) {
    title_->setText(title);
    title_->setAccessibleName(title);
    subtitle_->setText(subtitle);
    subtitle_->setVisible(!subtitle.isEmpty());
    updateGeometry();
}

void PageHeader::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    painter.fillRect(QRectF(0, height() - 1, width(), 1), rgb(colors(this).line));
}

class NavItem final : public QAbstractButton {
public:
    NavItem(const QString &iconName, const QString &label, int index, NavSidebar *owner)
        : QAbstractButton(owner), icon_(iconName), index_(index), owner_(owner) {
        setText(label);
        setAccessibleName(label);
        setCheckable(true);
        setAttribute(Qt::WA_Hover);
        setCursor(Qt::PointingHandCursor);
        setFocusPolicy(Qt::StrongFocus);
        setFont(roleFont(font(), Tokens::label));
        setFixedHeight(Tokens::rowHeight);
        setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Fixed);
        connect(this, &QAbstractButton::clicked, this, [this] { owner_->setCurrentIndex(index_); if (owner_->onChanged) owner_->onChanged(index_); });
    }
    QString badge;
protected:
    bool event(QEvent *event) override {
        if (event->type() == QEvent::HoverEnter || event->type() == QEvent::HoverLeave) update();
        return QAbstractButton::event(event);
    }
    void keyPressEvent(QKeyEvent *event) override {
        switch (event->key()) {
        case Qt::Key_Up: owner_->focusRelative(index_, -1); break;
        case Qt::Key_Down: owner_->focusRelative(index_, 1); break;
        case Qt::Key_Home: owner_->focusRelative(-1, 1); break;
        case Qt::Key_End: owner_->focusRelative(owner_->count(), -1); break;
        default: QAbstractButton::keyPressEvent(event);
        }
    }
    void paintEvent(QPaintEvent *) override {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        const auto &c = colors(this);
        const bool selected = isChecked();
        const bool hover = hovered(this);
        if (selected) {
            fillRounded(painter, rect(), 10, rgb(c.selection));
        } else if (hover) fillRounded(painter, rect(), Tokens::radiusControl, rgb(c.rowHover));
        const bool compact = owner_->compact();
        {
            const double iconX = compact ? (width() - Tokens::sidebarIcon) / 2.0 : 12.;
            paintIcon(painter, icon_, QRectF(iconX, (height() - Tokens::sidebarIcon) / 2.0, Tokens::sidebarIcon, Tokens::sidebarIcon),
                      rgb(selected ? c.iconAccent : c.iconBase));
        }
        if (!compact) {
            QFont labelFont = font();
            labelFont.setWeight(selected ? QFont::DemiBold : QFont::Medium);
            painter.setFont(labelFont);
            // Page labels are primary information; only section headings are muted.
            painter.setPen(rgb(c.text));
            int right = width() - 10;
            if (!badge.isEmpty()) {
                QFont tagFont = roleFont(font(), Tokens::caption);
                tagFont.setWeight(QFont::DemiBold);
                const int tagWidth = textWidth(tagFont, badge) + 16;
                const QRectF tag(right - tagWidth, (height() - 20) / 2.0, tagWidth, 20);
                fillRounded(painter, tag, 10, rgb(c.selection == c.surface ? c.chip : (selected ? c.surface : c.selection)));
                painter.save();
                painter.setFont(tagFont);
                painter.setPen(rgb(c.accent));
                painter.drawText(tag, Qt::AlignCenter, badge);
                painter.restore();
                right -= tagWidth + 8;
            }
            const QRectF box(44, 0, qMax(0, right - 44), height());
            painter.drawText(box, Qt::AlignVCenter | Qt::AlignLeft,
                             QFontMetrics(labelFont).elidedText(text(), Qt::ElideRight, int(box.width())));
        } else if (!badge.isEmpty()) {
            painter.setPen(Qt::NoPen);
            painter.setBrush(rgb(c.accent));
            painter.drawEllipse(QPointF(width() / 2.0 + 9, height() / 2.0 - 8), 3.5, 3.5);
        }
        if (keyboardFocus(this)) paintFocusRing(painter, rect(), Tokens::radiusControl, rgb(c.focus));
    }
private:
    QString icon_;
    int index_;
    NavSidebar *owner_;
};

NavSidebar::NavSidebar(QWidget *parent) : QWidget(parent) {
    layout_ = new QVBoxLayout(this);
    layout_->setContentsMargins(10, 14, 10, 14);
    layout_->setSpacing(3);
    layout_->addStretch();
    setAccessibleName(tr("설정 페이지"));
    setSizePolicy(QSizePolicy::Fixed, QSizePolicy::Preferred);
    setFixedWidth(Tokens::sidebarWidth);
}

void NavSidebar::setHeading(const QString &title, const QString &subtitle) {
    if (heading_) {
        layout_->removeWidget(heading_);
        delete heading_;
    }
    heading_ = new QWidget(this);
    auto *top = new QHBoxLayout(heading_);
    top->setContentsMargins(10,6,6,12);
    top->setSpacing(11);
    auto *logo=new QLabel(heading_);
    const QIcon mark(QStringLiteral("/usr/share/kokage/azure/app-tile.svg"));
    if (!mark.isNull()) {
        logo->setPixmap(mark.pixmap(QSize(34,34),devicePixelRatioF()));
        top->addWidget(logo);
    }
    auto *column = new QVBoxLayout;
    top->addLayout(column,1);
    column->setContentsMargins(0,0,0,0);
    column->setSpacing(3);
    column->addWidget(inkLabel(title, Tokens::title, ToneLabel::Ink::Text));
    if (!subtitle.isEmpty()) column->addWidget(inkLabel(subtitle, Tokens::small, ToneLabel::Ink::Sub));
    heading_->setVisible(!compact_);
    layout_->insertWidget(0, heading_);
}

void NavSidebar::addSection(const QString &title) {
    auto *label = inkLabel(title, Tokens::caption, ToneLabel::Ink::Sub);
    QFont strong = label->font();
    strong.setWeight(QFont::DemiBold);
    label->setFont(strong);
    label->setWordWrap(false);
    label->setAccessibleName(title);
    label->setContentsMargins(12, sections_.isEmpty() ? 0 : 14, 0, 4);
    label->setFixedHeight(sections_.isEmpty() ? 22 : 36);
    sections_.append(label);
    layout_->insertWidget(layout_->count() - 1, label);
}

int NavSidebar::addItem(const QString &iconName, const QString &label, const QString &description) {
    auto *item = new NavItem(iconName, label, items_.size(), this);
    // Items keep their fixed row height (NavItem); when the window is short the
    // sidebar scrolls instead (QScrollArea around it in kokage-control).
    item->setToolTip(description.isEmpty() ? label : description);
    if (!description.isEmpty()) item->setAccessibleDescription(description);
    items_.append(item);
    layout_->insertWidget(layout_->count() - 1, item);
    if (current_ < 0) setCurrentIndex(0);
    return items_.size() - 1;
}

void NavSidebar::setBadge(int index, const QString &badge) {
    if (index < 0 || index >= items_.size()) return;
    auto *item = static_cast<NavItem *>(items_[index]);
    item->badge = badge;
    item->setAccessibleDescription(badge.isEmpty() ? QString() : badge);
    item->update();
}

QString NavSidebar::label(int index) const { return index >= 0 && index < items_.size() ? items_[index]->text() : QString(); }

void NavSidebar::setCurrentIndex(int index) {
    if (index < 0 || index >= items_.size()) return;
    current_ = index;
    for (int i = 0; i < items_.size(); ++i) {
        items_[i]->setChecked(i == index);
        // One tab stop for the whole list; arrows move inside it.
        items_[i]->setFocusPolicy(i == index ? Qt::StrongFocus : Qt::ClickFocus);
    }
}

void NavSidebar::focusRelative(int from, int delta) {
    const int next = qBound(0, from + delta, int(items_.size()) - 1);
    items_[next]->setFocus(Qt::TabFocusReason);
    items_[next]->click();
}

void NavSidebar::setCompact(bool compact) {
    if (compact_ == compact) return;
    compact_ = compact;
    setFixedWidth(compact ? Tokens::sidebarCollapsed : Tokens::sidebarWidth);
    layout_->setContentsMargins(compact ? 6 : 10, 14, compact ? 7 : 10, 14);
    if (heading_) heading_->setVisible(!compact_);
    for (auto *section : std::as_const(sections_)) {
        section->setText(compact ? QString() : section->accessibleName());
        const bool first = section == sections_.first();
        section->setFixedHeight(compact ? (first ? 0 : 14) : (first ? 22 : 36));
    }
    for (auto *item : std::as_const(items_)) item->update();
}

QSize NavSidebar::sizeHint() const { return {compact_ ? Tokens::sidebarCollapsed : Tokens::sidebarWidth, 400}; }

void NavSidebar::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    const auto &c = colors(this);
    QLinearGradient wash(0,0,0,qMax(160,height()));
    wash.setColorAt(0,rgb(c.bar));wash.setColorAt(1,rgb(c.surface));
    painter.fillRect(rect(),wash);
    painter.fillRect(QRectF(width()-1,0,1,height()),rgb(c.line));
}

Page::Page(QWidget *parent) : QScrollArea(parent) {
    setWidgetResizable(true);
    setFrameShape(QFrame::NoFrame);
    setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
    auto *canvas = new QWidget;
    canvas->setObjectName(QStringLiteral("kokagePage"));
    outer_ = new QVBoxLayout(canvas);
    outer_->setContentsMargins(Tokens::pageMargin, 20, Tokens::pageMargin, Tokens::pageMargin);
    outer_->setSpacing(18);
    auto *column = new QWidget;
    column->setMaximumWidth(Tokens::contentMaxWidth);
    content_ = new QVBoxLayout(column);
    content_->setContentsMargins(0, 0, 0, 0);
    content_->setSpacing(18);
    outer_->addWidget(column, 0, Qt::AlignLeft);
    column->setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Preferred);
    setWidget(canvas);
    viewport()->setAutoFillBackground(false);
    canvas->setAutoFillBackground(false);
}

void Page::setHeader(QWidget *header) { content_->insertWidget(0, header); }

void Page::resizeEvent(QResizeEvent *event) {
    QScrollArea::resizeEvent(event);
    const int available = viewport()->width();
    const int margin = available < 480 ? 12 : available < 700 ? 18 : Tokens::pageMargin;
    if (outer_->contentsMargins().left() != margin)
        outer_->setContentsMargins(margin, margin, margin, margin);
}

void Page::finish() {
    content_->addStretch();
    // Fill the column to the cap: AlignLeft alone would shrink it to its hint.
    auto *column = content_->parentWidget();
    column->setMinimumWidth(0);
    outer_->setAlignment(column, Qt::Alignment());
    outer_->addStretch();
}

FlowRow::FlowRow(int minimumItemWidth, QWidget *parent) : QWidget(parent), minimum_(minimumItemWidth) {
    grid_ = new QGridLayout(this);
    grid_->setContentsMargins(0, 0, 0, 0);
    grid_->setSpacing(16);
}

void FlowRow::addWidget(QWidget *widget) {
    widgets_.append(widget);
    columns_ = 0;
    relayout();
}

void FlowRow::resizeEvent(QResizeEvent *event) {
    QWidget::resizeEvent(event);
    relayout();
}

void FlowRow::relayout() {
    if (widgets_.isEmpty()) return;
    const int available = qMax(1, width());
    int columns = qBound(1, (available + 16) / (minimum_ + 16), int(widgets_.size()));
    // Prefer balanced rows: 4 items in 3 columns read worse than 2×2.
    if (columns < widgets_.size() && widgets_.size() % columns && widgets_.size() % 2 == 0 && columns > 2) columns = 2;
    if (columns == columns_) return;
    columns_ = columns;
    for (auto *widget : std::as_const(widgets_)) grid_->removeWidget(widget);
    for (int i = 0; i < grid_->columnCount(); ++i) grid_->setColumnStretch(i, 0);
    for (int i = 0; i < widgets_.size(); ++i) grid_->addWidget(widgets_[i], i / columns, i % columns);
    for (int i = 0; i < columns; ++i) grid_->setColumnStretch(i, 1);
}

}
