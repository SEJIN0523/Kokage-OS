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

struct Choice { QString family, variant; QString studio{}; };

// {"variant":"light|dark","theme":"azure|sakura|…"} written by kokage-azure.
inline Choice recorded() {
    QFile file(markerDirectory() + QStringLiteral("/azure.json"));
    if (!file.open(QIODevice::ReadOnly)) return {};
    const auto object = QJsonDocument::fromJson(file.readAll()).object();
    Choice choice{object.value(QStringLiteral("theme")).toString(QStringLiteral("azure")), object.value(QStringLiteral("variant")).toString()};
    if (choice.variant != QLatin1String("light") && choice.variant != QLatin1String("dark")) return {};
    const auto style = object.value(QStringLiteral("studio")).toString();
    if (style == "line" || style == "ink" || style == "pearl") choice.studio = style;
    return choice;
}

inline const KokageUi::Tokens::Theme *find(const Choice &choice) {
    for (const auto &theme : KokageUi::Tokens::themes)
        if (choice.family == QLatin1String(theme.family) && choice.variant == QLatin1String(theme.variant)) return &theme;
    return nullptr;
}

// The running palette, when it is exactly one of the Kokage families.
inline const KokageUi::Tokens::Theme *current(const QPalette &palette) {
    const auto window = palette.color(QPalette::Active, QPalette::Window).rgba();
    for (const auto &theme : KokageUi::Tokens::themes)
        if (window == QRgb(theme.colors->window)) return &theme;
    return nullptr;
}

inline QString iconTheme(const Choice &choice) {
    QString family = choice.family;
    if (!family.isEmpty()) family[0] = family[0].toUpper();
    QString variant = choice.variant;
    variant[0] = variant[0].toUpper();
    QString name = QStringLiteral("Kokage-%1-%2").arg(family, variant);
    if (!choice.studio.isEmpty()) {
        const QString enhanced = name + QLatin1Char('-') + choice.studio;
        for (const auto &path : QIcon::themeSearchPaths())
            if (QFile::exists(path + QLatin1Char('/') + enhanced + QStringLiteral("/index.theme"))) return enhanced;
    }
    for (const auto &path : QIcon::themeSearchPaths())
        if (QFile::exists(path + QLatin1Char('/') + name + QStringLiteral("/index.theme"))) return name;
    return QStringLiteral("Kokage-Azure-") + variant;
}

inline void apply(const Choice &choice) {
    const auto *target = find(choice);
    // Only processes already on a Kokage palette follow (custom palettes stay).
    if (!target || !current(QApplication::palette())) return;
    QPalette palette = QApplication::palette();
    target->palette(palette);
    // lxqt-qtplugin may already have set a partial palette from lxqt.conf;
    // always complete it with the exact family palette.
    if (palette == QApplication::palette() && QIcon::themeName() == iconTheme(choice)) return;
    if (QIcon::themeName().startsWith(QLatin1String("Kokage-"))) QIcon::setThemeName(iconTheme(choice));
    QApplication::setPalette(palette);
    // Widgets that were given an explicit copy of the old Kokage palette (for
    // example PCManFM-Qt's folder view) do not inherit the application palette;
    // hand them the new one. Widgets with other explicit colours are left alone.
    for (auto *widget : QApplication::allWidgets()) {
        if (!widget->testAttribute(Qt::WA_SetPalette) || widget->isWindow()) continue;
        const QPalette mine = widget->palette();
        for (const auto &other : KokageUi::Tokens::themes) {
            if (&other == target) continue;
            if (mine.color(QPalette::Window).rgba() == QRgb(other.colors->window)) {
                widget->setPalette(palette);
                break;
            }
        }
    }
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
        const QString marker = markerDirectory() + QStringLiteral("/azure.json");
        if (QFile::exists(marker)) watcher.addPath(marker);
        connect(&watcher, &QFileSystemWatcher::directoryChanged, &delay, qOverload<>(&QTimer::start));
        connect(&watcher, &QFileSystemWatcher::fileChanged, &delay, qOverload<>(&QTimer::start));
        connect(&delay, &QTimer::timeout, this, [this, marker] {
            // An atomic replace drops the file watch; watch the new file again.
            if (QFile::exists(marker) && !watcher.files().contains(marker)) watcher.addPath(marker);
            const Choice choice = recorded();
            if (!choice.variant.isEmpty()) apply(choice);
        });
    }
    QFileSystemWatcher watcher;
    QTimer delay;
};

} // namespace KokageLiveTheme
