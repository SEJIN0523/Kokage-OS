// Kokage taskbar behaviour inside the existing lxqt-panel process (no new
// program, no resident service). Upstream LXQt shows a pinned launcher
// (QuickLaunchButton) and, once the application runs, a second task button
// (LXQtTaskGroup). Windows keeps one icon per application: the pinned icon
// gains a running indicator and switches to the open window. This adapter
// reproduces that with public Qt API only:
//   * a running application whose desktop file is pinned hides its task group
//     and marks the launcher kokageRunning / kokageActive (painted by the style);
//   * left click on such a launcher raises/minimises its window (one window)
//     or lists the windows (several); middle click starts another instance;
//   * unpinned applications keep the upstream task buttons unchanged.
// If lxqt-panel internals ever change, nothing is hidden (the upstream
// behaviour, duplicated icons, is the failure mode).
#pragma once
#include <QAbstractButton>
#include <QAction>
#include <QApplication>
#include <QFile>
#include <QFileInfo>
#include <QHash>
#include <QMenu>
#include <QMouseEvent>
#include <QChildEvent>
#include <QPointer>
#include <QRegularExpression>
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

inline bool isLauncher(const QWidget *w) { return w && w->inherits("QuickLaunchButton"); }
inline bool isTaskGroup(const QWidget *w) { return w && w->inherits("LXQtTaskGroup"); }
inline bool isTaskButton(const QWidget *w) { return w && w->inherits("LXQtTaskButton"); }

class Coordinator final : public QObject {
public:
    static Coordinator *instance() {
        static QPointer<Coordinator> self;
        if (!self) self = new Coordinator(qApp);
        return self;
    }
    void addLauncher(QToolButton *button) {
        if (!button || launchers.contains(button)) return;
        launchers << button;
        button->installEventFilter(this);
        connect(button, &QObject::destroyed, this, [this] { schedule(); });
        schedule();
    }
    void addGroup(QToolButton *group) {
        if (!group || groups.contains(group)) return;
        groups << group;
        group->installEventFilter(this);
        // Windows come and go as buttons inside the group's popup.
        for (auto *popup : group->findChildren<QWidget *>())
            if (popup->inherits("LXQtGroupPopup")) popup->installEventFilter(this);
        connect(group, &QAbstractButton::toggled, this, [this] { schedule(); });
        connect(group, &QObject::destroyed, this, [this] { schedule(); });
        for (auto *child : group->findChildren<QToolButton *>())
            if (child != group) connect(child, &QObject::destroyed, this, [this] { schedule(); });
        schedule();
    }

protected:
    bool eventFilter(QObject *object, QEvent *event) override {
        if (object->inherits("LXQtGroupPopup")) {
            if (event->type() == QEvent::ChildRemoved)
                if (auto *child = static_cast<QChildEvent *>(event)->child()) child->setProperty("kokageGone", true);
            if (event->type() == QEvent::ChildAdded || event->type() == QEvent::ChildRemoved) schedule();
            return false;
        }
        auto *button = qobject_cast<QToolButton *>(object);
        if (!button) return false;
        if (isTaskGroup(button)) {
            if (event->type() == QEvent::Show) {
                if (button->property("kokagePinned").toBool())
                    QTimer::singleShot(0, button, [button] { if (button->property("kokagePinned").toBool()) button->hide(); });
                schedule();
            }
            if (event->type() == QEvent::ChildAdded || event->type() == QEvent::ChildRemoved) schedule();
            return false;
        }
        if (!isLauncher(button) || !button->property("kokageRunning").toBool()) return false;
        if (event->type() != QEvent::MouseButtonPress && event->type() != QEvent::MouseButtonRelease
            && event->type() != QEvent::MouseButtonDblClick) return false;
        const auto *mouse = static_cast<QMouseEvent *>(event);
        if (mouse->button() == Qt::MiddleButton) {
            // Another instance, as Shift/middle click does on Windows.
            if (event->type() == QEvent::MouseButtonRelease && button->defaultAction()) button->defaultAction()->trigger();
            return true;
        }
        if (mouse->button() != Qt::LeftButton) return false;
        if (event->type() == QEvent::MouseButtonRelease && button->rect().contains(mouse->position().toPoint()))
            activate(button);
        return true;
    }

private:
    explicit Coordinator(QObject *parent) : QObject(parent) {}
    QList<QPointer<QToolButton>> launchers, groups;
    bool pending = false;

    void schedule() {
        if (pending) return;
        pending = true;
        QTimer::singleShot(0, this, [this] { pending = false; refresh(); });
    }
    static QList<QToolButton *> windowsOf(QToolButton *group) {
        QList<QToolButton *> windows;
        // One LXQtTaskButton per window lives in the group's popup, whether or
        // not upstream currently shows it.
        for (auto *child : group->findChildren<QToolButton *>()) {
            if (child != group && isTaskButton(child) && !isTaskGroup(child) && !child->property("kokageGone").toBool())
                windows << child;
        }
        return windows;
    }
    QToolButton *groupFor(QToolButton *launcher) const {
        auto *action = launcher->defaultAction();
        if (!action) return nullptr;
        const auto keys = desktopKeys(action->data().toString());
        if (keys.isEmpty()) return nullptr;
        for (const auto &group : groups) {
            if (group && keys.contains(normalized(group->objectName()))) return group;
        }
        return nullptr;
    }
    // Re-scan the panel itself: widgets created while the style was being
    // replaced (theme change, panel restyle) may never have been registered.
    void rescan() {
        for (auto *top : QApplication::topLevelWidgets()) {
            if (!top->objectName().startsWith(QLatin1String("LXQtPanel"))) continue;
            for (auto *button : top->findChildren<QToolButton *>()) {
                if (isLauncher(button) && !launchers.contains(button)) { launchers << button; button->installEventFilter(this); }
                else if (isTaskGroup(button) && !groups.contains(button)) {
                    groups << button;
                    button->installEventFilter(this);
                    connect(button, &QAbstractButton::toggled, this, [this] { schedule(); });
                    for (auto *popup : button->findChildren<QWidget *>())
                        if (popup->inherits("LXQtGroupPopup")) popup->installEventFilter(this);
                }
            }
        }
    }
    void refresh() {
        rescan();
        launchers.removeAll(nullptr);
        groups.removeAll(nullptr);
        QSet<QToolButton *> pinned;
        for (const auto &launcher : launchers) {
            auto *group = groupFor(launcher);
            const bool running = group && !windowsOf(group).isEmpty();
            bool active = false;
            if (running) {
                pinned.insert(group);
                for (auto *window : windowsOf(group)) active = active || window->isChecked();
                active = active || group->isChecked();
            }
            const bool changed = launcher->property("kokageRunning").toBool() != running
                                 || launcher->property("kokageActive").toBool() != active;
            launcher->setProperty("kokageRunning", running);
            launcher->setProperty("kokageActive", active);
            if (running) launcher->setToolTip(group->toolTip().isEmpty() ? launcher->defaultAction()->text() : group->toolTip());
            else if (launcher->defaultAction()) launcher->setToolTip(launcher->defaultAction()->toolTip());
            if (changed) launcher->update();
        }
        for (const auto &group : groups) {
            const bool hide = pinned.contains(group);
            if (group->property("kokagePinned").toBool() == hide) {
                if (hide && group->isVisible()) group->hide();
                continue;
            }
            group->setProperty("kokagePinned", hide);
            if (hide) group->hide();
            else QMetaObject::invokeMethod(group, "refreshVisibility", Qt::QueuedConnection);
        }
    }
    static void toggle(QToolButton *window) {
        QMetaObject::invokeMethod(window, window->isChecked() ? "minimizeApplication" : "raiseApplication");
    }
    void activate(QToolButton *launcher) {
        auto *group = groupFor(launcher);
        const auto windows = group ? windowsOf(group) : QList<QToolButton *>();
        if (windows.isEmpty()) {
            if (launcher->defaultAction()) launcher->defaultAction()->trigger();
            return;
        }
        if (windows.size() == 1) { toggle(windows.first()); return; }
        auto *menu = new QMenu(launcher);
        menu->setAttribute(Qt::WA_DeleteOnClose);
        for (auto *window : windows) {
            QPointer<QToolButton> target = window;
            auto *item = menu->addAction(window->icon(), window->text().isEmpty() ? window->toolTip() : window->text());
            item->setCheckable(true);
            item->setChecked(window->isChecked());
            connect(item, &QAction::triggered, menu, [target] {
                if (target) QMetaObject::invokeMethod(target, "raiseApplication");
            });
        }
        menu->addSeparator();
        QPointer<QToolButton> source = launcher;
        connect(menu->addAction(QIcon::fromTheme(QStringLiteral("window-new")), QStringLiteral("새 창")), &QAction::triggered, menu, [source] {
            if (source && source->defaultAction()) source->defaultAction()->trigger();
        });
        const QSize size = menu->sizeHint();
        QPoint at = launcher->mapToGlobal(QPoint(0, 0));
        at.ry() -= size.height() + 6;
        if (at.y() < 0) at = launcher->mapToGlobal(QPoint(0, launcher->height() + 6));
        menu->popup(at);
    }
};

} // namespace KokageTaskbar
