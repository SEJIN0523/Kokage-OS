// Live Light/Dark switching for every Qt process that uses the Kokage style.
// kokage-azure records the applied variant in ~/.config/kokage/azure.json as
// its last step. Each process watches that directory (one inotify watch, no
// timer, no extra process) and, when the variant changes, swaps the
// application palette and icon theme in place. Windows stay open; documents
// are never closed or reloaded. Processes with a custom (non-Azure) palette
// are left alone.
#pragma once
#include <QApplication>
#include <QDir>
#include <QFile>
#include <QFileSystemWatcher>
#include <QIcon>
#include <QJsonDocument>
#include <QJsonObject>
#include <QPointer>
#include <QStandardPaths>
#include <QTimer>
#include <QWidget>
#include "tokens.h"

namespace KokageLiveTheme {

inline QString markerDirectory() {
    return QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + QStringLiteral("/kokage");
}

inline QString recordedVariant() {
    QFile file(markerDirectory() + QStringLiteral("/azure.json"));
    if (!file.open(QIODevice::ReadOnly)) return {};
    const auto variant = QJsonDocument::fromJson(file.readAll()).object().value(QStringLiteral("variant")).toString();
    return variant == QLatin1String("light") || variant == QLatin1String("dark") ? variant : QString();
}

// "light"/"dark" when the running palette is exactly an Azure palette.
inline QString paletteVariant(const QPalette &palette) {
    const auto window = palette.color(QPalette::Active, QPalette::Window).name(QColor::HexRgb).toUpper();
    if (window == QString::fromLatin1(KokageUi::Tokens::lightWindow).toUpper()) return QStringLiteral("light");
    if (window == QString::fromLatin1(KokageUi::Tokens::darkWindow).toUpper()) return QStringLiteral("dark");
    return {};
}

inline void apply(const QString &variant) {
    const QString current = paletteVariant(QApplication::palette());
    if (current.isEmpty() || current == variant) return;
    QPalette palette = QApplication::palette();
    if (variant == QLatin1String("dark")) KokageUi::Tokens::darkPalette(palette);
    else KokageUi::Tokens::lightPalette(palette);
    const QString theme = QIcon::themeName();
    if (theme.startsWith(QLatin1String("Kokage-Azure-")))
        QIcon::setThemeName(variant == QLatin1String("dark") ? QStringLiteral("Kokage-Azure-Dark") : QStringLiteral("Kokage-Azure-Light"));
    QApplication::setPalette(palette);
    // Widgets that cached colours (style sheets built from the palette, icons)
    // are refreshed through the standard Qt notification.
    for (auto *widget : QApplication::allWidgets()) {
        QEvent change(QEvent::ThemeChange);
        QApplication::sendEvent(widget, &change);
        widget->update();
    }
}

class Watcher final : public QObject {
public:
    static void install() {
        static QPointer<Watcher> self;
        if (self || !qobject_cast<QApplication *>(QCoreApplication::instance())) return;
        if (qEnvironmentVariableIsSet("KOKAGE_NO_LIVE_THEME")) return;
        self = new Watcher(qApp);
    }

private:
    explicit Watcher(QObject *parent) : QObject(parent) {
        QDir().mkpath(markerDirectory());
        watcher.addPath(markerDirectory());
        // Debounced: the applier replaces several files in quick succession.
        delay.setSingleShot(true);
        delay.setInterval(400);
        connect(&watcher, &QFileSystemWatcher::directoryChanged, &delay, qOverload<>(&QTimer::start));
        connect(&delay, &QTimer::timeout, this, [] {
            const QString variant = recordedVariant();
            if (!variant.isEmpty()) apply(variant);
        });
    }
    QFileSystemWatcher watcher;
    QTimer delay;
};

} // namespace KokageLiveTheme
