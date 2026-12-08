// Kokage taskbar behaviour inside the existing lxqt-panel process (no new
// program, no resident service): one icon per application.
//
// v1.0.2 redesign. The 1.0.0/1.0.1 adapter hid LXQt's task group of a running
// pinned application. LXQt owns that visibility: every panel layout request
// realigns the task bar (LXQtPanel LayoutRequest -> Plugin::realign ->
// LXQtTaskBar::realign -> showOnlySettingChanged -> LXQtTaskGroup::
// refreshVisibility), which shows every group again; hiding it posted a new
// layout request, so lxqt-panel and Xorg ran an endless show/hide loop (high
// CPU, fan noise, a flickering duplicate icon).
//
// Now the adapter only touches widgets LXQt never re-shows on its own: the
// quick-launch buttons. While an application runs, its pinned launcher is
// hidden and LXQt's own task button (with the running/active indicator drawn
// by the Kokage style) stands for it; when the last window closes, the
// launcher returns. Visibility changes happen only when an application starts
// or stops — never in response to layout, show or realign events — and an
// unchanged state causes no widget call at all.
//
// Safety:
//   * kill switch: KOKAGE_TASKBAR_MERGE=0 or ~/.config/kokage/taskbar-merge-off
//     keeps the upstream behaviour (pinned and running icons side by side);
//   * circuit breaker: more than 30 launcher flips within 10 s restores every
//     launcher and stops the adapter for this panel session.
#pragma once
#include <QAbstractButton>
#include <QAction>
#include <QApplication>
#include <QChildEvent>
#include <QDateTime>
#include <QFile>
#include <QDir>
#include <QFileInfo>
#include <QSettings>
#include <QHash>
#include <QPointer>
#include <QRegularExpression>
#include <QSet>
#include <QStandardPaths>
#include <QTextStream>
#include <QTimer>
#include <QToolButton>

namespace KokageTaskbar {

inline QString normalized(QString text) {
    return text.toLower().remove(QRegularExpression(QStringLiteral("[^a-z0-9]")));
}

// Window-class candidates for a desktop file: StartupWMClass, the executable
// and the desktop ID. Wrapper launchers declare StartupWMClass.
inline QStringList desktopKeys(const QString &path) {
    static QHash<QString, QStringList> cache;
    if (cache.contains(path)) return cache.value(path);
    QStringList keys;
    QFile file(path);
    if (file.open(QIODevice::ReadOnly | QIODevice::Text)) {
        QTextStream in(&file);
        bool entry = false;
        while (!in.atEnd()) {
            const QString line = in.readLine().trimmed();
            if (line.startsWith(QLatin1Char('['))) { entry = line == QLatin1String("[Desktop Entry]"); continue; }
            if (!entry) continue;
            if (line.startsWith(QLatin1String("StartupWMClass="))) keys << normalized(line.mid(15));
            if (line.startsWith(QLatin1String("Exec="))) {
                const auto parts = line.mid(5).split(QLatin1Char(' '), Qt::SkipEmptyParts);
                for (const auto &part : parts) {
                    if (part.contains(QLatin1Char('=')) || part == QLatin1String("env")) continue;
                    keys << normalized(QFileInfo(part).fileName());
                    break;
                }
            }
        }
    }
    if (!path.isEmpty()) keys << normalized(QFileInfo(path).completeBaseName());
    keys.removeAll(QString());
    keys.removeDuplicates();
    cache.insert(path, keys);
    return keys;
}

// Short application name for a window class ("firefox-esr" → "Firefox"), from the
// installed .desktop files (Name[ko], else Name). Used by the text top bar so a
// window reads as its app, not its long title. Cached; empty when unknown.
// User's own words for apps on the top bar (설정 → 개인화 → 상단 바 이름):
// ~/.config/kokage/top-bar-names.conf, "[Names]" section, key = .desktop id or
// window class (e.g. steam=게임). Re-read when the file changes.
inline QString userName(const QString &key) {
    static QHash<QString, QString> names;
    static QDateTime stamp;
    const QString path = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation)
                         + QStringLiteral("/kokage/top-bar-names.conf");
    const QDateTime now = QFileInfo(path).lastModified();
    if (now != stamp) {
        stamp = now;
        names.clear();
        QSettings file(path, QSettings::IniFormat);
        file.beginGroup(QStringLiteral("Names"));
        for (const auto &k : file.childKeys()) {
            const QString v = file.value(k).toString().trimmed();
            if (!v.isEmpty()) names.insert(normalized(k), v);
        }
    }
    return names.value(normalized(key));
}

inline QString appName(const QString &windowClass) {
    static QHash<QString, QString> names;
    static QHash<QString, QString> ids;  // window-class key → .desktop id
    static bool loaded = false;
    if (!loaded) {
        loaded = true;
        const QStringList dirs{QDir::homePath() + QStringLiteral("/.local/share/applications"),
                               QStringLiteral("/usr/local/share/applications"), QStringLiteral("/usr/share/applications")};
        for (const auto &dir : dirs) {
            for (const auto &info : QDir(dir).entryInfoList({QStringLiteral("*.desktop")}, QDir::Files)) {
                QFile file(info.filePath());
                if (!file.open(QIODevice::ReadOnly | QIODevice::Text)) continue;
                QString name, nameKo;
                bool entry = false, hidden = false;
                while (!file.atEnd()) {
                    const QString line = QString::fromUtf8(file.readLine()).trimmed();
                    if (line.startsWith(QLatin1Char('['))) { entry = line == QLatin1String("[Desktop Entry]"); continue; }
                    if (!entry) continue;
                    if (line.startsWith(QLatin1String("Name[ko]="))) nameKo = line.mid(9);
                    else if (line.startsWith(QLatin1String("Name="))) name = line.mid(5);
                    else if (line == QLatin1String("NoDisplay=true")) hidden = true;
                }
                const QString label = nameKo.isEmpty() ? name : nameKo;
                if (label.isEmpty()) continue;
                for (const auto &key : desktopKeys(info.filePath())) {
                    if (!names.contains(key) || !hidden) names.insert(key, label);
                    if (!ids.contains(key) || !hidden) ids.insert(key, info.completeBaseName());
                }
            }
        }
    }
    if (const QString own = userName(windowClass); !own.isEmpty()) return own;
    if (const QString own = userName(ids.value(normalized(windowClass))); !own.isEmpty()) return own;
    // Short everyday names for the core apps (the design reads "파일 · 메모장 · 브라우저").
    static const QHash<QString, QString> shortNames{
        {QStringLiteral("pcmanfm-qt"), QStringLiteral("파일")}, {QStringLiteral("kokage-files"), QStringLiteral("파일")},
        {QStringLiteral("kwrite"), QStringLiteral("메모장")}, {QStringLiteral("featherpad"), QStringLiteral("메모장")},
        {QStringLiteral("firefox-esr"), QStringLiteral("브라우저")}, {QStringLiteral("firefox"), QStringLiteral("브라우저")},
        {QStringLiteral("navigator"), QStringLiteral("브라우저")}, {QStringLiteral("chromium"), QStringLiteral("브라우저")},
        {QStringLiteral("qterminal"), QStringLiteral("터미널")}, {QStringLiteral("kokage-control"), QStringLiteral("설정")},
        {QStringLiteral("qalculate-qt"), QStringLiteral("계산기")}, {QStringLiteral("lximage-qt"), QStringLiteral("사진")},
        {QStringLiteral("mpv"), QStringLiteral("동영상")}, {QStringLiteral("kokage-capture"), QStringLiteral("캡처")},
        {QStringLiteral("lxqt-archiver"), QStringLiteral("압축")}, {QStringLiteral("screengrab"), QStringLiteral("캡처")}};
    const QString key = normalized(windowClass);
    for (auto it = shortNames.cbegin(); it != shortNames.cend(); ++it)
        if (normalized(it.key()) == key) return it.value();
    return names.value(key);
}

inline bool isLauncher(const QWidget *w) { return w && w->inherits("QuickLaunchButton"); }
inline bool isTaskGroup(const QWidget *w) { return w && w->inherits("LXQtTaskGroup"); }
inline bool isTaskButton(const QWidget *w) { return w && w->inherits("LXQtTaskButton"); }

inline bool disabledByUser() {
    if (qEnvironmentVariable("KOKAGE_TASKBAR_MERGE") == QLatin1String("0")) return true;
    return QFile::exists(QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation)
                         + QStringLiteral("/kokage/taskbar-merge-off"));
}

class Coordinator final : public QObject {
public:
    // nullptr when the user switched the adapter off.
    static Coordinator *instance() {
        static const bool off = disabledByUser();
        static QPointer<Coordinator> self;
        if (off) return nullptr;
        if (!self) self = new Coordinator(qApp);
        return self;
    }
    void addLauncher(QToolButton *button) {
        if (stopped || !button || launchers.contains(button)) return;
        launchers << button;
        connect(button, &QObject::destroyed, this, [this] { schedule(); });
        schedule();
    }
    void addGroup(QToolButton *group) {
        if (stopped || !group || groups.contains(group)) return;
        watch(group);
        schedule();
    }

protected:
    // Only window arrival/departure matters. Show/Hide/layout events of task
    // groups are deliberately ignored: they belong to LXQt.
    bool eventFilter(QObject *object, QEvent *event) override {
        if ((event->type() == QEvent::ChildAdded || event->type() == QEvent::ChildRemoved) && object->inherits("LXQtGroupPopup")) {
            if (event->type() == QEvent::ChildRemoved)
                if (auto *child = static_cast<QChildEvent *>(event)->child()) child->setProperty("kokageGone", true);
            schedule();
        }
        return false;
    }

private:
    explicit Coordinator(QObject *parent) : QObject(parent) {}
    QList<QPointer<QToolButton>> launchers, groups;
    QList<qint64> flips;
    bool pending = false;
    bool stopped = false;

    void watch(QToolButton *group) {
        groups << group;
        connect(group, &QObject::destroyed, this, [this] { schedule(); });
        for (auto *popup : group->findChildren<QWidget *>())
            if (popup->inherits("LXQtGroupPopup")) popup->installEventFilter(this);
    }
    void schedule() {
        if (pending || stopped) return;
        pending = true;
        QTimer::singleShot(0, this, [this] { pending = false; refresh(); });
    }
    static int windowCount(QToolButton *group) {
        int count = 0;
        for (auto *child : group->findChildren<QToolButton *>())
            if (child != group && isTaskButton(child) && !isTaskGroup(child) && !child->property("kokageGone").toBool()) ++count;
        return count;
    }
    // Widgets created while the style was being replaced may have missed polish().
    void rescan() {
        for (auto *top : QApplication::topLevelWidgets()) {
            if (!top->objectName().startsWith(QLatin1String("LXQtPanel"))) continue;
            for (auto *button : top->findChildren<QToolButton *>()) {
                if (isLauncher(button) && !launchers.contains(button)) {
                    launchers << button;
                    connect(button, &QObject::destroyed, this, [this] { schedule(); });
                } else if (isTaskGroup(button) && !groups.contains(button)) {
                    watch(button);
                }
            }
        }
    }
    void refresh() {
        if (stopped) return;
        rescan();
        launchers.removeAll(nullptr);
        groups.removeAll(nullptr);
        QSet<QString> running;
        for (const auto &group : groups)
            if (windowCount(group) > 0) running.insert(normalized(group->objectName()));
        for (const auto &launcher : launchers) {
            auto *action = launcher->defaultAction();
            if (!action) continue;
            bool hide = false;
            for (const auto &key : desktopKeys(action->data().toString()))
                if (running.contains(key)) { hide = true; break; }
            if (launcher->isHidden() == hide) continue; // same state: touch nothing
            launcher->setVisible(!hide);
            if (tripped()) return;
        }
    }
    // A flip happens only when an application starts or stops; a burst means
    // something fights the adapter — give up instead of looping.
    bool tripped() {
        const qint64 now = QDateTime::currentMSecsSinceEpoch();
        flips << now;
        while (!flips.isEmpty() && now - flips.first() > 10000) flips.removeFirst();
        if (flips.size() <= 30) return false;
        stopped = true;
        for (const auto &launcher : launchers) if (launcher && launcher->isHidden()) launcher->show();
        qWarning("kokage: taskbar merge stopped after repeated changes; pinned and running icons are shown side by side");
        return true;
    }
};

} // namespace KokageTaskbar
