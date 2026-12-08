// Kokage Capture — screen capture with a small editor (Qt 6 Widgets + Kokage UI Kit).
// Runs only when invoked (Print key, menu). No resident process.
//
//   kokage-capture                 capture overlay, region mode (Print)
//   kokage-capture --mode region|window|full [--delay SECONDS]
//   kokage-capture --editor        editor window with "새 캡처" (menu entry)
//   kokage-capture --sample FILE   use FILE instead of the screen; nothing is
//                                  written to disk (review/sample mode)
//
// By default every capture is copied to the clipboard and saved as PNG in
// (both switchable from the settings button, stored in ~/.config/kokage/capture.conf)
// ~/사진/스크린샷 (XDG pictures directory). Edits update both.
#include "kit.h"
#include "x11.h"

#include <QApplication>
#include <cstdio>
#include <QClipboard>
#include <QCommandLineParser>
#include <QDateTime>
#include <QDesktopServices>
#include <QDir>
#include <QFileDialog>
#include <QHBoxLayout>
#include <QKeyEvent>
#include <QLabel>
#include <QMenu>
#include <QMimeData>
#include <QSettings>
#include <QMouseEvent>
#include <QPainter>
#include <QPainterPath>
#include <QPointer>
#include <QProcess>
#include <QScreen>
#include <QStandardPaths>
#include <QTimer>
#include <QUrl>
#include <QVBoxLayout>
#include <cmath>
#include <functional>

using namespace KokageUi;

namespace {

enum class Mode { Region, Window, Full };

QString sampleImage;      // --sample: screen replaced by a fixture, no disk writes
bool sandboxed() { return !sampleImage.isEmpty(); }

// ------------------------------------------------------------------ capture
// One frozen grab per screen, in physical pixels.
struct Shot {
    QScreen *screen = nullptr;
    QImage image;         // physical pixels
    QRect logical;        // screen geometry (logical)
    qreal ratio = 1;      // physical / logical
};

QList<Shot> grabScreens() {
    QList<Shot> shots;
    for (auto *screen : QGuiApplication::screens()) {
        Shot shot;
        shot.screen = screen;
        shot.logical = screen->geometry();
        shot.ratio = screen->devicePixelRatio();
        if (sandboxed()) {
            QImage fixture(sampleImage);
            const QSize physical = (QSizeF(shot.logical.size()) * shot.ratio).toSize();
            shot.image = fixture.isNull() ? QImage(physical, QImage::Format_RGB32)
                                          : fixture.scaled(physical, Qt::IgnoreAspectRatio, Qt::SmoothTransformation);
            if (fixture.isNull()) shot.image.fill(QColor(0x2F6DB8));
        } else {
            QPixmap pixmap = screen->grabWindow(0);
            shot.image = pixmap.toImage().convertToFormat(QImage::Format_RGB32);
        }
        shot.image.setDevicePixelRatio(1);
        shots << shot;
        if (sandboxed()) break;
    }
    return shots;
}

// ~/.config/kokage/capture.conf: [General] autoCopy, autoSave (both on by default).
bool option(const char *key) {
    QSettings settings(QStringLiteral("kokage"), QStringLiteral("capture"));
    return settings.value(QLatin1String(key), true).toBool();
}
void setOption(const char *key, bool on) {
    QSettings settings(QStringLiteral("kokage"), QStringLiteral("capture"));
    settings.setValue(QLatin1String(key), on);
}

QString saveDirectory() {
    QString pictures = QStandardPaths::writableLocation(QStandardPaths::PicturesLocation);
    if (pictures.isEmpty()) pictures = QDir::homePath();
    return pictures + QStringLiteral("/스크린샷");
}

// ------------------------------------------------------------------ overlay
// Frozen screen, dimmed; drag a region, click a window or click anywhere for
// the full screen. A floating mode bar sits at the top centre (Windows-like).
class Overlay final : public QWidget {
public:
    std::function<void(const QImage &)> onCaptured;
    std::function<void()> onCancelled;

    Overlay(const Shot &shot, Mode mode) : shot_(shot), mode_(mode) {
        // Override-redirect: the window manager must not shrink the frozen
        // screen to the work area (the taskbar is part of the capture).
        setWindowFlags(Qt::FramelessWindowHint | Qt::WindowStaysOnTopHint | Qt::Tool | Qt::X11BypassWindowManagerHint);
        setAttribute(Qt::WA_DeleteOnClose);
        setMouseTracking(true);
        setCursor(Qt::CrossCursor);
        setGeometry(shot.logical);
        windows_ = KokageX11::windows();
        auto *bar = new QFrame(this);
        bar->setObjectName(QStringLiteral("captureBar"));
        bar->setAutoFillBackground(false);
        auto *row = new QHBoxLayout(bar);
        row->setContentsMargins(8, 8, 8, 8);
        row->setSpacing(8);
        modes_ = new Segmented({QStringLiteral("영역"), QStringLiteral("창"), QStringLiteral("전체 화면")}, bar);
        modes_->setItemEnabled(1, KokageX11::connection() != nullptr || sandboxed());
        modes_->setCurrentIndex(int(mode));
        modes_->onChanged = [this](int index) { mode_ = Mode(index); hover_ = {}; update(); };
        auto *close = new IconButton(QStringLiteral("close"), QStringLiteral("취소 (Esc)"), bar);
        QObject::connect(close, &QToolButton::clicked, this, [this] { cancel(); });
        row->addWidget(modes_);
        row->addWidget(close);
        bar->adjustSize();
        bar->move((width() - bar->width()) / 2, 16);
        bar_ = bar;
        bar->installEventFilter(this);
    }

protected:
    bool eventFilter(QObject *object, QEvent *event) override {
        if (object == bar_ && event->type() == QEvent::Paint) {
            QPainter p(bar_);
            Paint::surface(p, QRectF(bar_->rect()).adjusted(.5, .5, -.5, -.5), colors(this), Tokens::radiusCard, true);
        }
        return QWidget::eventFilter(object, event);
    }
    void showEvent(QShowEvent *) override {
        setGeometry(shot_.logical);
        activateWindow();
        raise();
        grabKeyboard();
    }
    void keyPressEvent(QKeyEvent *event) override {
        if (event->key() == Qt::Key_Escape) cancel();
        else if ((event->key() == Qt::Key_Return || event->key() == Qt::Key_Enter) && mode_ == Mode::Full) finish(QRect(QPoint(), shot_.image.size()));
        else if (event->key() == Qt::Key_1) modes_->setCurrentIndex(0), mode_ = Mode::Region, update();
        else if (event->key() == Qt::Key_2) modes_->setCurrentIndex(1), mode_ = Mode::Window, update();
        else if (event->key() == Qt::Key_3) modes_->setCurrentIndex(2), mode_ = Mode::Full, update();
    }
    void mousePressEvent(QMouseEvent *event) override {
        if (event->button() == Qt::RightButton) { cancel(); return; }
        if (event->button() != Qt::LeftButton) return;
        if (mode_ == Mode::Region) { dragging_ = true; from_ = to_ = event->position().toPoint(); update(); }
    }
    void mouseMoveEvent(QMouseEvent *event) override {
        cursor_ = event->position().toPoint();
        if (dragging_) to_ = cursor_;
        if (mode_ == Mode::Window) hover_ = windowAt(cursor_);
        update();
    }
    void mouseReleaseEvent(QMouseEvent *event) override {
        if (event->button() != Qt::LeftButton) return;
        if (mode_ == Mode::Full) { finish(QRect(QPoint(), shot_.image.size())); return; }
        if (mode_ == Mode::Window) {
            const QRect target = windowAt(event->position().toPoint());
            if (!target.isEmpty()) finish(physical(target));
            return;
        }
        if (!dragging_) return;
        dragging_ = false;
        const QRect selection = QRect(from_, to_).normalized();
        if (selection.width() < 4 || selection.height() < 4) { update(); return; }
        finish(physical(selection));
    }
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.drawImage(rect(), shot_.image);
        const auto &c = colors(this);
        QRect focus;
        if (mode_ == Mode::Region && dragging_) focus = QRect(from_, to_).normalized();
        if (mode_ == Mode::Window) focus = hover_;
        if (mode_ == Mode::Full) focus = rect();
        QPainterPath dim;
        dim.addRect(rect());
        if (!focus.isEmpty()) { QPainterPath hole; hole.addRect(focus); dim = dim.subtracted(hole); }
        p.fillPath(dim, QColor(0, 0, 0, 110));
        if (!focus.isEmpty() && mode_ != Mode::Full) {
            p.setPen(QPen(rgb(c.accentDeco), 2));
            p.setBrush(Qt::NoBrush);
            p.drawRect(QRectF(focus).adjusted(1, 1, -1, -1));
            const QRect size = physical(focus);
            const QString label = QStringLiteral("%1 × %2").arg(size.width()).arg(size.height());
            QFont font = roleFont(this->font(), Tokens::small);
            p.setFont(font);
            const QRect box = p.fontMetrics().boundingRect(label).adjusted(-8, -4, 8, 4);
            QRect at = box.translated(focus.left() - box.left(), focus.bottom() + 8 - box.top());
            if (at.bottom() > height() - 8) at.moveBottom(focus.top() - 8);
            Paint::tooltip(p, at, c);
            p.setPen(rgb(c.tooltipText));
            p.drawText(at, Qt::AlignCenter, label);
        }
        // Hint under the mode bar.
        const QString hint = mode_ == Mode::Region ? QStringLiteral("드래그해서 영역을 고르세요 · Esc 취소")
                           : mode_ == Mode::Window ? QStringLiteral("캡처할 창을 누르세요 · Esc 취소")
                                                   : QStringLiteral("화면을 누르거나 Enter · Esc 취소");
        p.setFont(roleFont(font(), Tokens::small));
        const QRect hintBox = p.fontMetrics().boundingRect(hint).adjusted(-10, -5, 10, 5);
        const QRect at = hintBox.translated(width() / 2 - hintBox.center().x(), bar_->geometry().bottom() + 10 - hintBox.top());
        Paint::tooltip(p, at, c);
        p.setPen(rgb(c.tooltipText));
        p.drawText(at, Qt::AlignCenter, hint);
    }

private:
    Shot shot_;
    Mode mode_;
    Segmented *modes_ = nullptr;
    QWidget *bar_ = nullptr;
    QList<KokageX11::Window> windows_;
    bool dragging_ = false;
    QPoint from_, to_, cursor_;
    QRect hover_;
    bool done_ = false;

    QRect physical(const QRect &logical) const {
        const qreal r = qreal(shot_.image.width()) / qMax(1, width());
        return QRect(QPoint(qRound(logical.left() * r), qRound(logical.top() * r)),
                     QSize(qRound(logical.width() * r), qRound(logical.height() * r))).intersected(QRect(QPoint(), shot_.image.size()));
    }
    // Window frames are root-pixel rectangles; map into this screen (logical).
    QRect windowAt(const QPoint &point) const {
        const qreal r = shot_.ratio;
        const QPoint origin = (QPointF(shot_.logical.topLeft()) * r).toPoint();
        for (const auto &window : windows_) {
            const QRect frame = window.frame.translated(-origin);
            const QRect logical(QPoint(qFloor(frame.left() / r), qFloor(frame.top() / r)), QSize(qCeil(frame.width() / r), qCeil(frame.height() / r)));
            if (logical.contains(point)) return logical.intersected(rect());
        }
        return {};
    }
    void finish(const QRect &area) {
        if (done_ || area.isEmpty()) return;
        done_ = true;
        releaseKeyboard();
        const QImage result = shot_.image.copy(area);
        hide();
        if (onCaptured) onCaptured(result);
        close();
    }
    void cancel() {
        if (done_) return;
        done_ = true;
        releaseKeyboard();
        hide();
        if (onCancelled) onCancelled();
        close();
    }
};

// ------------------------------------------------------------------ editor canvas
enum class Tool { None, Crop, Arrow, Rect, Mosaic };

class Canvas final : public QWidget {
public:
    std::function<void()> onChanged;
    Tool tool = Tool::None;

    Canvas() { setMouseTracking(true); setMinimumSize(320, 200); setFocusPolicy(Qt::StrongFocus); }
    void setImage(const QImage &image) { image_ = image; undo_.clear(); redo_.clear(); update(); }
    const QImage &image() const { return image_; }
    bool canUndo() const { return !undo_.isEmpty(); }
    bool canRedo() const { return !redo_.isEmpty(); }
    void undo() { if (undo_.isEmpty()) return; redo_ << image_; image_ = undo_.takeLast(); changed(); }
    void redo() { if (redo_.isEmpty()) return; undo_ << image_; image_ = redo_.takeLast(); changed(); }
    QSize sizeHint() const override { return {880, 560}; }
    void demo() {
        QImage next = image_;
        QPainter p(&next);
        p.setRenderHint(QPainter::Antialiasing);
        drawMark(p, QPointF(80, 380), QPointF(300, 220), Tool::Arrow, stroke());
        drawMark(p, QPointF(330, 140), QPointF(620, 300), Tool::Rect, stroke());
        p.end();
        pixelate(next, QRect(660, 380, 200, 120));
        undo_ << image_;
        image_ = next;
        changed();
    }

protected:
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        const auto &c = colors(this);
        p.fillRect(rect(), rgb(c.surfaceSunken));
        if (image_.isNull()) return;
        const QRectF view = viewRect();
        p.setRenderHint(QPainter::SmoothPixmapTransform);
        p.drawImage(view, image_);
        p.setPen(QPen(rgb(c.border), 1));
        p.drawRect(view.adjusted(-.5, -.5, .5, .5));
        if (!dragging_) return;
        p.setRenderHint(QPainter::Antialiasing);
        const QRectF area = QRectF(toView(from_), toView(to_)).normalized();
        if (tool == Tool::Crop) {
            QPainterPath dim; dim.addRect(view);
            QPainterPath keep; keep.addRect(area);
            p.fillPath(dim.subtracted(keep), QColor(0, 0, 0, 120));
            p.setPen(QPen(rgb(c.accentDeco), 2));
            p.drawRect(area);
        } else if (tool == Tool::Mosaic) {
            p.setPen(QPen(rgb(c.accentDeco), 1.5, Qt::DashLine));
            p.drawRect(area);
        } else {
            const qreal scale = view.width() / image_.width();
            drawMark(p, toView(from_), toView(to_), tool, stroke() * scale);
        }
    }
    void mousePressEvent(QMouseEvent *event) override {
        if (event->button() != Qt::LeftButton || tool == Tool::None || image_.isNull()) return;
        dragging_ = true;
        from_ = to_ = toImage(event->position());
        update();
    }
    void mouseMoveEvent(QMouseEvent *event) override {
        setCursor(tool == Tool::None ? Qt::ArrowCursor : Qt::CrossCursor);
        if (!dragging_) return;
        to_ = toImage(event->position());
        update();
    }
    void mouseReleaseEvent(QMouseEvent *event) override {
        if (!dragging_ || event->button() != Qt::LeftButton) return;
        dragging_ = false;
        to_ = toImage(event->position());
        const QRect area = QRectF(from_, to_).normalized().toAlignedRect().intersected(image_.rect());
        if (tool != Tool::Arrow && (area.width() < 3 || area.height() < 3)) { update(); return; }
        if (tool == Tool::Arrow && QLineF(from_, to_).length() < 6) { update(); return; }
        QImage next = image_;
        if (tool == Tool::Crop) next = image_.copy(area);
        else if (tool == Tool::Mosaic) pixelate(next, area);
        else {
            QPainter p(&next);
            p.setRenderHint(QPainter::Antialiasing);
            drawMark(p, from_, to_, tool, stroke());
        }
        undo_ << image_;
        redo_.clear();
        image_ = next;
        changed();
    }

private:
    QImage image_;
    QList<QImage> undo_, redo_;
    bool dragging_ = false;
    QPointF from_, to_;

    static QColor markColor() { return QColor(0xE5, 0x3E, 0x3E); }
    qreal stroke() const { return qBound(3.0, image_.width() / 320.0, 8.0); }
    void changed() { update(); if (onChanged) onChanged(); }
    QRectF viewRect() const {
        if (image_.isNull()) return {};
        const QRectF room = QRectF(rect()).adjusted(16, 16, -16, -16);
        const qreal ratio = devicePixelRatioF();
        // Never enlarge beyond 1 image pixel per device pixel.
        const qreal scale = qMin(1.0 / ratio, qMin(room.width() / image_.width(), room.height() / image_.height()));
        const QSizeF size(image_.width() * scale, image_.height() * scale);
        return QRectF(room.center().x() - size.width() / 2, room.center().y() - size.height() / 2, size.width(), size.height());
    }
    QPointF toImage(const QPointF &point) const {
        const QRectF view = viewRect();
        const qreal scale = image_.width() / view.width();
        return QPointF(qBound(0.0, (point.x() - view.left()) * scale, qreal(image_.width())),
                       qBound(0.0, (point.y() - view.top()) * scale, qreal(image_.height())));
    }
    QPointF toView(const QPointF &point) const {
        const QRectF view = viewRect();
        const qreal scale = view.width() / image_.width();
        return QPointF(view.left() + point.x() * scale, view.top() + point.y() * scale);
    }
    static void drawMark(QPainter &p, QPointF a, QPointF b, Tool tool, qreal width) {
        p.setPen(QPen(markColor(), width, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
        p.setBrush(Qt::NoBrush);
        if (tool == Tool::Rect) { p.drawRect(QRectF(a, b).normalized()); return; }
        const QLineF line(a, b);
        const qreal head = qMax(12.0, width * 4.5);
        const qreal angle = std::atan2(line.dy(), line.dx());
        const QPointF left = b - QPointF(std::cos(angle - 0.45) * head, std::sin(angle - 0.45) * head);
        const QPointF right = b - QPointF(std::cos(angle + 0.45) * head, std::sin(angle + 0.45) * head);
        p.drawLine(QLineF(a, b - QPointF(std::cos(angle) * head * 0.6, std::sin(angle) * head * 0.6)));
        p.setBrush(markColor());
        p.drawPolygon(QPolygonF{b, left, right});
    }
    static void pixelate(QImage &image, const QRect &area) {
        const int block = qMax(8, qMin(area.width(), area.height()) / 12);
        QPainter p(&image);
        for (int y = area.top(); y <= area.bottom(); y += block)
            for (int x = area.left(); x <= area.right(); x += block) {
                const QRect cell = QRect(x, y, block, block).intersected(area);
                quint64 r = 0, g = 0, b = 0, n = 0;
                for (int yy = cell.top(); yy <= cell.bottom(); yy += 2)
                    for (int xx = cell.left(); xx <= cell.right(); xx += 2) {
                        const QRgb v = image.pixel(xx, yy);
                        r += qRed(v); g += qGreen(v); b += qBlue(v); ++n;
                    }
                if (n) p.fillRect(cell, QColor(int(r / n), int(g / n), int(b / n)));
            }
    }
};

// ------------------------------------------------------------------ editor window
class Editor final : public QWidget {
public:
    Editor() {
        setWindowTitle(QStringLiteral("Kokage 캡처"));
        setWindowIcon(QIcon::fromTheme(QStringLiteral("kokage-capture"), QIcon::fromTheme(QStringLiteral("camera-photo"))));
        auto *outer = new QVBoxLayout(this);
        outer->setContentsMargins(0, 0, 0, 0);
        outer->setSpacing(0);
        auto *toolbar = new QWidget;
        auto *row = new QHBoxLayout(toolbar);
        row->setContentsMargins(12, 10, 12, 10);
        row->setSpacing(6);
        auto *capture = new Button(QStringLiteral("새 캡처"), Button::Variant::Primary, QStringLiteral("camera"));
        captureMode_ = new Segmented({QStringLiteral("영역"), QStringLiteral("창"), QStringLiteral("전체")});
        captureMode_->setCurrentIndex(0);
        captureMode_->setItemEnabled(1, KokageX11::connection() != nullptr || sandboxed());
        delay_ = new Dropdown;
        delay_->addItems({QStringLiteral("바로"), QStringLiteral("3초 후"), QStringLiteral("5초 후"), QStringLiteral("10초 후")});
        delay_->setAccessibleName(QStringLiteral("지연"));
        row->addWidget(capture);
        row->addWidget(captureMode_);
        row->addWidget(delay_);
        row->addSpacing(12);
        const struct { const char *icon; const char *label; Tool tool; } tools[] = {
            {"crop", "자르기", Tool::Crop}, {"arrow-draw", "화살표", Tool::Arrow},
            {"rect", "사각형", Tool::Rect}, {"mosaic", "모자이크", Tool::Mosaic}};
        for (const auto &t : tools) {
            auto *button = new IconButton(QString::fromLatin1(t.icon), QString::fromUtf8(t.label), toolbar, 36);
            button->setCheckable(true);
            button->setEnabled(false);
            const Tool tool = t.tool;
            QObject::connect(button, &QToolButton::toggled, this, [this, button, tool](bool on) {
                if (on) for (auto *other : toolButtons_) if (other != button) other->setChecked(false);
                canvas_->tool = on ? tool : (canvas_->tool == tool ? Tool::None : canvas_->tool);
            });
            toolButtons_ << button;
            row->addWidget(button);
        }
        row->addSpacing(6);
        undo_ = new IconButton(QStringLiteral("undo"), QStringLiteral("실행 취소 (Ctrl+Z)"), toolbar, 36);
        redo_ = new IconButton(QStringLiteral("redo"), QStringLiteral("다시 실행 (Ctrl+Y)"), toolbar, 36);
        row->addWidget(undo_);
        row->addWidget(redo_);
        row->addStretch(1);
        copy_ = new Button(QStringLiteral("복사"), Button::Variant::Secondary, QStringLiteral("copy"));
        saveAs_ = new Button(QStringLiteral("다른 이름으로 저장"), Button::Variant::Secondary, QStringLiteral("download"));
        folder_ = new IconButton(QStringLiteral("folder"), QStringLiteral("스크린샷 폴더 열기"), toolbar, 36);
        auto *options = new IconButton(QStringLiteral("gear"), QStringLiteral("캡처 설정"), toolbar, 36);
        auto *menu = new QMenu(options);
        auto *autoCopy = menu->addAction(QStringLiteral("캡처하면 클립보드에 복사"));
        auto *autoSave = menu->addAction(QStringLiteral("캡처하면 파일로 저장 (사진/스크린샷)"));
        for (auto [action, key] : {std::pair{autoCopy, "autoCopy"}, std::pair{autoSave, "autoSave"}}) {
            action->setCheckable(true);
            action->setChecked(option(key));
            QObject::connect(action, &QAction::toggled, this, [key](bool on) { setOption(key, on); });
        }
        QObject::connect(options, &QToolButton::clicked, this, [options, menu] {
            menu->popup(options->mapToGlobal(QPoint(0, options->height())));
        });
        row->addWidget(copy_);
        row->addWidget(saveAs_);
        row->addWidget(folder_);
        row->addWidget(options);
        outer->addWidget(toolbar);
        canvas_ = new Canvas;
        outer->addWidget(canvas_, 1);
        status_ = new InfoBar(Tone::Neutral, QStringLiteral("새 캡처를 누르거나 Print 키를 누르세요."),
                              QStringLiteral("영역은 Win+Shift+S, 화면 분할은 Win+Z"));
        auto *statusHost = new QWidget;
        auto *statusBox = new QVBoxLayout(statusHost);
        statusBox->setContentsMargins(12, 8, 12, 12);
        statusBox->addWidget(status_);
        outer->addWidget(statusHost);
        save_.setSingleShot(true);
        save_.setInterval(500);
        QObject::connect(&save_, &QTimer::timeout, this, [this] { store(false); });
        QObject::connect(capture, &QPushButton::clicked, this, [this] { startCapture(Mode(captureMode_->currentIndex()), delaySeconds()); });
        QObject::connect(undo_, &QToolButton::clicked, this, [this] { canvas_->undo(); });
        QObject::connect(redo_, &QToolButton::clicked, this, [this] { canvas_->redo(); });
        QObject::connect(copy_, &QPushButton::clicked, this, [this] { copy(); report(QStringLiteral("클립보드에 복사했습니다")); });
        QObject::connect(saveAs_, &QPushButton::clicked, this, [this] { saveAs(); });
        QObject::connect(folder_, &QToolButton::clicked, this, [] {
            if (sandboxed()) return;
            QDir().mkpath(saveDirectory());
            // Open in Kokage 파일, not whatever claimed inode/directory (Firefox did).
            if (!QProcess::startDetached(QStringLiteral("kokage-files"), {saveDirectory()}))
                QDesktopServices::openUrl(QUrl::fromLocalFile(saveDirectory()));
        });
        canvas_->onChanged = [this] {
            refreshActions();
            if (option("autoCopy")) copy();
            if (option("autoSave") && !file_.isEmpty()) save_.start();
        };
        refreshActions();
        resize(960, 680);
    }

    // Alt+Print: the active window, no overlay.
    void captureActive(int delay) {
        QTimer::singleShot(150 + delay * 1000, this, [this] {
            const auto window = KokageX11::activeWindow();
            const QRect frame = window ? KokageX11::frameRect(window) : QRect();
            const auto shots = grabScreens();
            for (const auto &shot : shots) {
                const QRect physical((QPointF(shot.logical.topLeft()) * shot.ratio).toPoint(), shot.image.size());
                const QRect area = frame.intersected(physical);
                if (!area.isEmpty()) { captured(shot.image.copy(area.translated(-physical.topLeft()))); return; }
            }
            startCapture(Mode::Window, 0);
        });
    }
    void startCapture(Mode mode, int delay) {
        hide();
        // Let the compositor remove this window before the screen is frozen.
        QTimer::singleShot(250 + delay * 1000, this, [this, mode] {
            const auto shots = grabScreens();
            QScreen *pointer = QGuiApplication::screenAt(QCursor::pos());
            pending_ = 0;
            for (const auto &shot : shots) {
                if (mode == Mode::Full && shots.size() > 1 && shot.screen != pointer) continue;
                auto *overlay = new Overlay(shot, mode);
                overlays_ << overlay;
                ++pending_;
                overlay->onCaptured = [this](const QImage &image) { closeOverlays(); captured(image); };
                overlay->onCancelled = [this] { closeOverlays(); cancelled(); };
                overlay->show();
            }
        });
    }
    void captured(const QImage &image) {
        canvas_->setImage(image);
        for (auto *button : toolButtons_) { button->setEnabled(true); button->setChecked(false); }
        file_.clear();
        const bool copied = option("autoCopy");
        if (copied) copy();
        if (option("autoSave")) store(true);
        else report(copied ? QStringLiteral("클립보드에 복사했습니다") : QStringLiteral("캡처했습니다"),
                    QStringLiteral("자동 저장이 꺼져 있습니다 — 다른 이름으로 저장을 이용하세요."), Tone::Accent);
        refreshActions();
        showNormal();
        raise();
        activateWindow();
    }
    void cancelled() {
        if (canvas_->image().isNull() && quitOnCancel) { qApp->quit(); return; }
        showNormal();
    }
    bool quitOnCancel = false;
    void demoMarks() { canvas_->demo(); }

protected:
    void keyPressEvent(QKeyEvent *event) override {
        if (event->matches(QKeySequence::Undo)) canvas_->undo();
        else if (event->matches(QKeySequence::Redo) || (event->modifiers() == Qt::ControlModifier && event->key() == Qt::Key_Y)) canvas_->redo();
        else if (event->matches(QKeySequence::Copy)) { copy(); report(QStringLiteral("클립보드에 복사했습니다")); }
        else if (event->matches(QKeySequence::New)) startCapture(Mode(captureMode_->currentIndex()), delaySeconds());
        else if (event->matches(QKeySequence::Save) || event->matches(QKeySequence::SaveAs)) saveAs();
        else QWidget::keyPressEvent(event);
    }
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.fillRect(rect(), rgb(colors(this).window));
    }

private:
    Canvas *canvas_ = nullptr;
    Segmented *captureMode_ = nullptr;
    Dropdown *delay_ = nullptr;
    QList<IconButton *> toolButtons_;
    IconButton *undo_ = nullptr, *redo_ = nullptr, *folder_ = nullptr;
    Button *copy_ = nullptr, *saveAs_ = nullptr;
    InfoBar *status_ = nullptr;
    QList<QPointer<Overlay>> overlays_;
    int pending_ = 0;
    QString file_;
    QTimer save_;

    int delaySeconds() const { return QList<int>{0, 3, 5, 10}.value(delay_->currentIndex(), 0); }
    void closeOverlays() {
        for (auto &overlay : overlays_) if (overlay) { overlay->onCancelled = nullptr; overlay->onCaptured = nullptr; overlay->close(); }
        overlays_.clear();
    }
    void refreshActions() {
        const bool has = !canvas_->image().isNull();
        undo_->setEnabled(canvas_->canUndo());
        redo_->setEnabled(canvas_->canRedo());
        copy_->setEnabled(has);
        saveAs_->setEnabled(has && !sandboxed());
        folder_->setEnabled(!sandboxed());
    }
    void copy() {
        if (canvas_->image().isNull()) return;
        QApplication::clipboard()->setImage(canvas_->image());
    }
    void report(const QString &title, const QString &body = {}, Tone tone = Tone::Success) {
        status_->setMessage(tone, title, body);
    }
    // Automatic save: one file per capture, rewritten after each edit.
    void store(bool first) {
        if (canvas_->image().isNull()) return;
        if (sandboxed()) {
            report(QStringLiteral("클립보드에 복사했습니다"), QStringLiteral("예시 모드 — 파일로 저장하지 않습니다"), Tone::Accent);
            return;
        }
        if (file_.isEmpty()) {
            QDir().mkpath(saveDirectory());
            const QString stamp = QDateTime::currentDateTime().toString(QStringLiteral("yyyy-MM-dd HHmmss"));
            file_ = saveDirectory() + QStringLiteral("/스크린샷 ") + stamp + QStringLiteral(".png");
            for (int n = 2; QFileInfo::exists(file_); ++n)
                file_ = saveDirectory() + QStringLiteral("/스크린샷 %1 (%2).png").arg(stamp).arg(n);
        }
        if (canvas_->image().save(file_, "PNG")) {
            const QString shown = QDir::home().relativeFilePath(file_);
            const bool copied = option("autoCopy");
            report(first ? (copied ? QStringLiteral("클립보드에 복사하고 저장했습니다") : QStringLiteral("저장했습니다"))
                         : (copied ? QStringLiteral("편집 내용을 저장하고 복사했습니다") : QStringLiteral("편집 내용을 저장했습니다")),
                   QStringLiteral("~/") + shown);
        } else {
            report(QStringLiteral("파일로 저장하지 못했습니다"), QStringLiteral("클립보드에는 복사되어 있습니다. 다른 이름으로 저장을 이용하세요."), Tone::Warning);
            file_.clear();
        }
    }
    void saveAs() {
        if (canvas_->image().isNull() || sandboxed()) return;
        QDir().mkpath(saveDirectory());
        const QString target = QFileDialog::getSaveFileName(this, QStringLiteral("다른 이름으로 저장"),
            file_.isEmpty() ? saveDirectory() : file_, QStringLiteral("PNG 이미지 (*.png);;JPEG 이미지 (*.jpg *.jpeg)"));
        if (target.isEmpty()) return;
        if (canvas_->image().save(target)) report(QStringLiteral("저장했습니다"), target);
        else report(QStringLiteral("저장하지 못했습니다"), target, Tone::Danger);
    }
};

} // namespace

int main(int argc, char **argv) {
    QApplication app(argc, argv);
    QApplication::setApplicationName(QStringLiteral("kokage-capture"));
    QApplication::setApplicationDisplayName(QStringLiteral("Kokage 캡처"));
    QApplication::setDesktopFileName(QStringLiteral("kokage-capture"));
    QCommandLineParser parser;
    parser.setApplicationDescription(QStringLiteral("Kokage 화면 캡처"));
    const QCommandLineOption helpOption = parser.addHelpOption();
    QCommandLineOption modeOption(QStringLiteral("mode"), QStringLiteral("region | window | full | active"), QStringLiteral("mode"), QStringLiteral("region"));
    QCommandLineOption delayOption(QStringLiteral("delay"), QStringLiteral("초 단위 지연"), QStringLiteral("seconds"), QStringLiteral("0"));
    QCommandLineOption editorOption(QStringLiteral("editor"), QStringLiteral("편집 창부터 엽니다"));
    QCommandLineOption sampleOption(QStringLiteral("sample"), QStringLiteral("화면 대신 이 이미지를 씁니다(파일 저장 안 함)"), QStringLiteral("file"));
    QCommandLineOption renderOption(QStringLiteral("render"), QStringLiteral("예시 모드 화면을 PNG로 그리고 끝냅니다(검토용)"), QStringLiteral("file"));
    QCommandLineOption toolOption(QStringLiteral("render-edits"), QStringLiteral("검토용 표시 몇 개를 그립니다"));
    parser.addOptions({modeOption, delayOption, editorOption, sampleOption, renderOption, toolOption});
    // parse() + normal return instead of process(): no exit() from inside Qt.
    if (!parser.parse(QCoreApplication::arguments())) {
        fprintf(stderr, "%s\n", qPrintable(parser.errorText()));
        return 2;
    }
    if (parser.isSet(helpOption)) {
        printf("%s", qPrintable(parser.helpText()));
        return 0;
    }
    sampleImage = parser.value(sampleOption);
    const QString modeName = parser.value(modeOption);
    const Mode mode = modeName == QLatin1String("window") ? Mode::Window : modeName == QLatin1String("full") ? Mode::Full : Mode::Region;
    Editor editor;
    if (parser.isSet(renderOption) && sandboxed()) {
        // Review only: editor with the sample capture (and optional marks).
        editor.resize(1040, 700);
        editor.captured(grabScreens().value(0).image.copy(QRect(120, 80, 900, 560)));
        if (parser.isSet(toolOption)) editor.demoMarks();
        QTimer::singleShot(300, &app, [&] { editor.grab().save(parser.value(renderOption)); app.quit(); });
        return app.exec();
    }
    if (parser.isSet(editorOption)) {
        editor.show();
    } else {
        editor.quitOnCancel = true;
        const int delay = qBound(0, parser.value(delayOption).toInt(), 30);
        if (modeName == QLatin1String("active") && !sandboxed()) editor.captureActive(delay);
        else editor.startCapture(mode, delay);
    }
    return app.exec();
}
