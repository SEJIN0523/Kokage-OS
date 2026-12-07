// Kokage Snap — Windows-11-style layout picker for the active window (Win+Z).
// A small popup shows five layouts; each zone is clickable and moves the
// window that was active when the picker opened into that part of the work
// area, through the standard EWMH request KWin already honours. KWin's own
// quick tiling (Win+arrows) is untouched. Runs only when invoked.
//
//   kokage-snap               picker for the active window
//   kokage-snap --sample      picker without a target (review screenshots;
//                             no window is moved)
//   kokage-snap --apply L:Z   no picker: put the active window into zone Z of
//                             layout L (0-based; e.g. 0:0 left half, 4:3
//                             bottom-right quarter) — for shortcuts and tests
#include "kit.h"
#include "x11.h"

#include <QApplication>
#include <cstdio>
#include <QCommandLineParser>
#include <QCursor>
#include <QHBoxLayout>
#include <QKeyEvent>
#include <QMouseEvent>
#include <QPainter>
#include <QScreen>
#include <QTimer>
#include <QVBoxLayout>

using namespace KokageUi;

namespace {

// Zones as fractions of the work area.
struct Layout { QString name; QList<QRectF> zones; };

const QList<Layout> &layouts() {
    static const QList<Layout> list{
        {QStringLiteral("2분할"), {{0, 0, .5, 1}, {.5, 0, .5, 1}}},
        {QStringLiteral("2분할 (2:1)"), {{0, 0, 2.0 / 3, 1}, {2.0 / 3, 0, 1.0 / 3, 1}}},
        {QStringLiteral("3분할"), {{0, 0, 1.0 / 3, 1}, {1.0 / 3, 0, 1.0 / 3, 1}, {2.0 / 3, 0, 1.0 / 3, 1}}},
        {QStringLiteral("3분할 (왼쪽 크게)"), {{0, 0, .5, 1}, {.5, 0, .5, .5}, {.5, .5, .5, .5}}},
        {QStringLiteral("4분할"), {{0, 0, .5, .5}, {.5, 0, .5, .5}, {0, .5, .5, .5}, {.5, .5, .5, .5}}},
    };
    return list;
}

// One layout thumbnail; hovering a zone highlights it.
class LayoutTile final : public QWidget {
public:
    std::function<void(QRectF)> onPicked;
    explicit LayoutTile(const Layout &layout) : layout_(layout) {
        setMouseTracking(true);
        setAttribute(Qt::WA_Hover);
        setFixedSize(112, 72);
        setToolTip(layout.name);
        setAccessibleName(layout.name);
    }
protected:
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing);
        const auto &c = colors(this);
        const QRectF area = QRectF(rect()).adjusted(4, 4, -4, -4);
        for (int i = 0; i < layout_.zones.size(); ++i) {
            const QRectF zone = cell(area, layout_.zones[i]);
            const bool hot = i == hover_;
            p.setPen(QPen(rgb(hot ? c.accent : c.strokeStrong), 1));
            p.setBrush(rgb(hot ? c.accentDeco : c.controlBg));
            p.drawRoundedRect(zone, 4, 4);
        }
    }
    void mouseMoveEvent(QMouseEvent *event) override { setHover(zoneAt(event->position())); }
    void leaveEvent(QEvent *) override { setHover(-1); }
    void mouseReleaseEvent(QMouseEvent *event) override {
        const int zone = zoneAt(event->position());
        if (event->button() == Qt::LeftButton && zone >= 0 && onPicked) onPicked(layout_.zones[zone]);
    }
private:
    Layout layout_;
    int hover_ = -1;
    static QRectF cell(const QRectF &area, const QRectF &zone) {
        return QRectF(area.left() + zone.left() * area.width(), area.top() + zone.top() * area.height(),
                      zone.width() * area.width(), zone.height() * area.height()).adjusted(2, 2, -2, -2);
    }
    int zoneAt(const QPointF &point) const {
        const QRectF area = QRectF(rect()).adjusted(4, 4, -4, -4);
        for (int i = 0; i < layout_.zones.size(); ++i)
            if (cell(area, layout_.zones[i]).adjusted(-2, -2, 2, 2).contains(point)) return i;
        return -1;
    }
    void setHover(int zone) { if (zone != hover_) { hover_ = zone; update(); } }
};

class Picker final : public QWidget {
public:
    Picker(xcb_window_t target, bool sample) : target_(target), sample_(sample) {
        setWindowFlags(Qt::Popup | Qt::FramelessWindowHint);
        setAttribute(Qt::WA_DeleteOnClose);
        auto *outer = new QVBoxLayout(this);
        outer->setContentsMargins(16, 14, 16, 16);
        outer->setSpacing(10);
        const QString name = target ? KokageX11::title(target) : QString();
        auto *heading = text(QStringLiteral("화면 분할"), Tokens::subtitle);
        outer->addWidget(heading);
        auto *hint = note(target || sample ? (name.isEmpty() ? QStringLiteral("창을 놓을 자리를 누르세요 · Esc 닫기")
                                                             : QStringLiteral("‘%1’을 놓을 자리를 누르세요").arg(name.left(40)))
                                           : QStringLiteral("분할할 창이 없습니다. 창을 먼저 선택하세요."));
        outer->addWidget(hint);
        auto *grid = new QHBoxLayout;
        grid->setSpacing(10);
        for (const auto &layout : layouts()) {
            auto *tile = new LayoutTile(layout);
            tile->setEnabled(target_ != 0 || sample_);
            tile->onPicked = [this](QRectF zone) { place(zone); };
            grid->addWidget(tile);
        }
        outer->addLayout(grid);
        outer->addWidget(note(QStringLiteral("Win+←/→/↑/↓: 빠른 반쪽·모서리 배치 (KWin)")));
        adjustSize();
    }
    void present() {
        // Above the target window's title bar, like the maximise-button flyout.
        QScreen *screen = QGuiApplication::screenAt(QCursor::pos());
        if (!screen) screen = QGuiApplication::primaryScreen();
        QRect area = screen->availableGeometry();
        QPoint at(area.center().x() - width() / 2, area.top() + 12);
        if (target_) {
            const qreal r = screen->devicePixelRatio();
            const QRect frame = KokageX11::frameRect(target_);
            if (!frame.isEmpty()) {
                const QPoint top((frame.center().x()) / r, frame.top() / r);
                at = QPoint(top.x() - width() / 2, top.y() + 8);
            }
        }
        at.setX(qBound(area.left() + 8, at.x(), area.right() - width() - 8));
        at.setY(qBound(area.top() + 8, at.y(), area.bottom() - height() - 8));
        move(at);
        show();
        activateWindow();
    }
protected:
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        Paint::surface(p, QRectF(rect()).adjusted(.5, .5, -.5, -.5), colors(this), Tokens::radiusCard, true);
    }
    void keyPressEvent(QKeyEvent *event) override {
        if (event->key() == Qt::Key_Escape) close();
        else QWidget::keyPressEvent(event);
    }
private:
    xcb_window_t target_;
    bool sample_;
public:
    void place(const QRectF &zone) {
        if (sample_ || !target_) { close(); return; }
        // Work area (taskbar excluded) of the screen holding the window's centre.
        QRect area = KokageX11::workArea();
        const QRect frame = KokageX11::frameRect(target_);
        if (QGuiApplication::screens().size() > 1) {
            for (auto *screen : QGuiApplication::screens()) {
                const qreal r = screen->devicePixelRatio();
                const QRect physical((QPointF(screen->geometry().topLeft()) * r).toPoint(), (QSizeF(screen->geometry().size()) * r).toSize());
                if (physical.contains(frame.center()))
                    area = QRect((QPointF(screen->availableGeometry().topLeft()) * r).toPoint(), (QSizeF(screen->availableGeometry().size()) * r).toSize());
            }
        }
        if (area.isEmpty()) { close(); return; }
        const QRect target(qRound(area.left() + zone.left() * area.width()), qRound(area.top() + zone.top() * area.height()),
                           qRound(zone.width() * area.width()), qRound(zone.height() * area.height()));
        KokageX11::placeFrame(target_, target);
        close();
    }
};

} // namespace

int main(int argc, char **argv) {
    QApplication app(argc, argv);
    QApplication::setApplicationName(QStringLiteral("kokage-snap"));
    QApplication::setDesktopFileName(QStringLiteral("kokage-snap"));
    QCommandLineParser parser;
    parser.setApplicationDescription(QStringLiteral("Kokage 화면 분할"));
    const QCommandLineOption helpOption = parser.addHelpOption();
    QCommandLineOption sampleOption(QStringLiteral("sample"), QStringLiteral("창을 옮기지 않는 예시 모드"));
    QCommandLineOption applyOption(QStringLiteral("apply"), QStringLiteral("레이아웃:칸 (예: 0:0)"), QStringLiteral("layout:zone"));
    parser.addOption(sampleOption);
    parser.addOption(applyOption);
    // parse() + normal return instead of process(): no exit() from inside Qt.
    if (!parser.parse(QCoreApplication::arguments())) {
        fprintf(stderr, "%s\n", qPrintable(parser.errorText()));
        return 2;
    }
    if (parser.isSet(helpOption)) {
        printf("%s", qPrintable(parser.helpText()));
        return 0;
    }
    const bool sample = parser.isSet(sampleOption);
    xcb_window_t target = 0;
    if (!sample) {
        target = KokageX11::activeWindow();
        if (target && !KokageX11::isNormal(target)) target = 0;
    }
    if (parser.isSet(applyOption)) {
        const auto parts = parser.value(applyOption).split(QLatin1Char(':'));
        const int layout = parts.value(0).toInt(), zone = parts.value(1).toInt();
        if (!target || parts.size() != 2 || layout < 0 || layout >= layouts().size() || zone < 0 || zone >= layouts()[layout].zones.size())
            return 2;
        Picker picker(target, false);
        picker.place(layouts()[layout].zones[zone]);
        return 0;
    }
    auto *picker = new Picker(target, sample);
    QObject::connect(picker, &QObject::destroyed, &app, &QCoreApplication::quit);
    picker->present();
    return app.exec();
}
