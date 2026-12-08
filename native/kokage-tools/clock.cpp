// Kokage desktop clock: the large time at the bottom left of the desktop with a
// one-line battery summary under it ("배터리로 5시간 12분 · 지금 6.1W · 충전 한도 80%").
//
// A plain frameless window kept below normal windows, skipped by the taskbar
// and pager, never focused and transparent to the mouse, so the desktop under
// it still works. Wakes once a minute (aligned to the minute) — no polling
// loop. Off when ~/.config/kokage/desktop-clock-off exists (설정 → 개인화).
#include <QApplication>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QGuiApplication>
#include <QLocale>
#include <QPainter>
#include <QScreen>
#include <QStandardPaths>
#include <QTimer>
#include <QWidget>

#include "x11.h"

namespace {

QString readLine(const QString &path) {
    QFile file(path);
    return file.open(QIODevice::ReadOnly) ? QString::fromUtf8(file.readAll()).trimmed() : QString();
}

QString configDir() {
    return QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + QStringLiteral("/kokage");
}

// "배터리로 5시간 12분 · 지금 6.1W · 충전 한도 80%", or empty without a battery.
QString batteryLine() {
    const auto batteries = QDir(QStringLiteral("/sys/class/power_supply")).entryList({QStringLiteral("BAT*")}, QDir::Dirs);
    if (batteries.isEmpty()) return {};
    const QString base = QStringLiteral("/sys/class/power_supply/") + batteries.first() + QLatin1Char('/');
    const QString status = readLine(base + QStringLiteral("status"));
    double power = readLine(base + QStringLiteral("power_now")).toDouble();
    double energy = readLine(base + QStringLiteral("energy_now")).toDouble();
    if (power <= 0) {
        const double volts = readLine(base + QStringLiteral("voltage_now")).toDouble();
        power = readLine(base + QStringLiteral("current_now")).toDouble() / 1e6 * volts;
        energy = readLine(base + QStringLiteral("charge_now")).toDouble() / 1e6 * volts;
    }
    QStringList parts;
    if (status == QLatin1String("Discharging") && power > 1e5) {
        const int minutes = int(energy / power * 60);
        parts << QStringLiteral("배터리로 %1시간 %2분").arg(minutes / 60).arg(minutes % 60);
        parts << QStringLiteral("지금 %1W").arg(power / 1e6, 0, 'f', 1);
    } else if (status == QLatin1String("Charging")) {
        parts << QStringLiteral("충전 중 %1%").arg(readLine(base + QStringLiteral("capacity")));
    } else {
        parts << QStringLiteral("%1% · 전원 연결됨").arg(readLine(base + QStringLiteral("capacity")));
    }
    const QString limit = readLine(base + QStringLiteral("charge_control_end_threshold"));
    if (!limit.isEmpty() && limit != QLatin1String("100")) parts << QStringLiteral("충전 한도 %1%").arg(limit);
    return parts.join(QStringLiteral(" · "));
}

class Clock : public QWidget {
public:
    Clock() {
        setWindowFlags(Qt::FramelessWindowHint | Qt::WindowStaysOnBottomHint | Qt::Tool
                       | Qt::WindowDoesNotAcceptFocus | Qt::WindowTransparentForInput);
        setAttribute(Qt::WA_TranslucentBackground);
        setAttribute(Qt::WA_ShowWithoutActivating);
        setWindowTitle(QStringLiteral("Kokage 시계"));
        tick();
    }

    void tick() {
        battery_ = batteryLine();
        place();
        update();
        // Next wake-up just after the next minute boundary.
        const QDateTime now = QDateTime::currentDateTime();
        const int ms = (60 - now.time().second()) * 1000 - now.time().msec() + 200;
        QTimer::singleShot(ms, this, [this] { tick(); });
    }

protected:
    void changeEvent(QEvent *event) override {
        if (event->type() == QEvent::PaletteChange || event->type() == QEvent::ThemeChange) update();
        QWidget::changeEvent(event);
    }

    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.setRenderHint(QPainter::TextAntialiasing);
        const QColor ink = palette().color(QPalette::WindowText);
        QFont big = font();
        big.setPixelSize(bigSize());
        big.setWeight(QFont::Medium);
        big.setLetterSpacing(QFont::PercentageSpacing, 96);
        QFont small = font();
        small.setPixelSize(qRound(bigSize() * 0.2));
        p.setFont(big);
        // Soft shadow so the time stays readable on any wallpaper.
        const QString time = QLocale(QLocale::Korean).toString(QTime::currentTime(), QStringLiteral("H:mm"));
        const QFontMetrics fb(big);
        const int baseline = fb.ascent();
        p.setPen(QColor(0, 0, 0, ink.lightness() > 128 ? 90 : 0));
        p.drawText(2, baseline + 2, time);
        p.setPen(ink);
        p.drawText(0, baseline, time);
        if (!battery_.isEmpty()) {
            p.setFont(small);
            p.setPen(QColor(ink.red(), ink.green(), ink.blue(), 190));
            p.drawText(2, fb.height() + QFontMetrics(small).ascent() + 4, battery_);
        }
    }

private:
    int bigSize() const {
        const QScreen *screen = QGuiApplication::primaryScreen();
        return qRound((screen ? screen->geometry().height() : 1080) * 0.052);
    }

    void place() {
        const QRect area = KokageX11::workArea().isValid() ? KokageX11::workArea()
                                                         : QGuiApplication::primaryScreen()->availableGeometry();
        QFont big = font();
        big.setPixelSize(bigSize());
        QFont small = font();
        small.setPixelSize(qRound(bigSize() * 0.2));
        const QFontMetrics fb(big), fs(small);
        const int w = qMax(fb.horizontalAdvance(QStringLiteral("00:00")), fs.horizontalAdvance(battery_)) + 8;
        const int h = fb.height() + fs.height() + 10;
        const int margin = qRound(area.height() * 0.08);
        setGeometry(area.left() + qRound(area.width() * 0.06), area.bottom() - margin - h, w, h);
    }

    QString battery_;
};

}  // namespace

int main(int argc, char **argv) {
    QApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("kokage-desktop-clock"));
    app.setQuitOnLastWindowClosed(true);
    if (QFile::exists(configDir() + QStringLiteral("/desktop-clock-off"))) return 0;
    Clock clock;
    clock.winId();  // create the X window so its state can be set before it maps
    if (auto *c = KokageX11::connection()) {
        // Not a task: keep it out of the top bar, the pager and Alt+Tab, below
        // every window, on all desktops (Qt::Tool alone left it in LXQt's list).
        const xcb_atom_t state[] = {KokageX11::atom("_NET_WM_STATE_SKIP_TASKBAR"), KokageX11::atom("_NET_WM_STATE_SKIP_PAGER"),
                                    KokageX11::atom("_NET_WM_STATE_BELOW"), KokageX11::atom("_NET_WM_STATE_STICKY")};
        xcb_change_property(c, XCB_PROP_MODE_REPLACE, xcb_window_t(clock.winId()), KokageX11::atom("_NET_WM_STATE"),
                            XCB_ATOM_ATOM, 32, 4, state);
        const uint32_t all = 0xFFFFFFFF;
        xcb_change_property(c, XCB_PROP_MODE_REPLACE, xcb_window_t(clock.winId()), KokageX11::atom("_NET_WM_DESKTOP"),
                            XCB_ATOM_CARDINAL, 32, 1, &all);
        xcb_flush(c);
    }
    clock.show();
    return app.exec();
}
