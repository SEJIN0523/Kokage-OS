// Kokage Control Center — on-demand Qt 6 settings hub built on the Kokage UI Kit.
// Authentication, storage, power and package operations stay with the existing
// system tools (UDisks2/Polkit, kokage-profile, kokage-azure, APT front ends).
// Collectors run only when a page is shown or refreshed; nothing polls.
#include <QtWidgets>
#include "kit.h"
#include "widgets.h"
#include <pwd.h>
#include <unistd.h>

using namespace KokageUi;
using Variant = Button::Variant;

static QString sizeText(double bytes) {
    return bytes < 0 ? QStringLiteral("정보 없음") : QLocale().formattedDataSize(qint64(bytes), 1, QLocale::DataSizeTraditionalFormat);
}

static QString findExecutable(const QString &program) { return QStandardPaths::findExecutable(program); }

static QHash<QString, QString> rowsOf(const QJsonObject &data, const QString &title) {
    QHash<QString, QString> rows;
    for (const auto &value : data["sections"].toArray()) {
        const auto section = value.toObject();
        if (section["title"].toString() != title) continue;
        for (const auto &row : section["rows"].toArray())
            if (row.toArray().size() == 2) rows.insert(row.toArray()[0].toString(), row.toArray()[1].toString());
    }
    return rows;
}

static QList<QPair<QString, QString>> orderedRows(const QJsonObject &data, const QString &title) {
    QList<QPair<QString, QString>> rows;
    for (const auto &value : data["sections"].toArray()) {
        const auto section = value.toObject();
        if (section["title"].toString() != title) continue;
        for (const auto &row : section["rows"].toArray())
            if (row.toArray().size() == 2) rows.append({row.toArray()[0].toString(), row.toArray()[1].toString()});
    }
    return rows;
}

static void clearLayout(QLayout *layout) {
    while (auto *item = layout->takeAt(0)) {
        if (auto *widget = item->widget()) widget->deleteLater();
        if (auto *child = item->layout()) clearLayout(child);
        delete item;
    }
}

// A host whose content is rebuilt whenever its collector answers.
class Area final : public QWidget {
public:
    Area() {
        box = new QVBoxLayout(this);
        box->setContentsMargins(0, 0, 0, 0);
        box->setSpacing(16);
    }
    void reset() { clearLayout(box); }
    QVBoxLayout *box;
};

// Selectable mode card (시스템 모드). Painted like a card; checked = selected.
class ModeCard final : public QAbstractButton {
public:
    ModeCard(const QString &mode, const QString &name, const QString &description, const QString &iconName)
        : mode_(mode), icon_(iconName) {
        setProperty("mode", mode);
        setCheckable(true);
        setAccessibleName(name);
        setAccessibleDescription(description);
        setToolTip(description);
        setAttribute(Qt::WA_Hover);
        setCursor(Qt::PointingHandCursor);
        setFocusPolicy(Qt::StrongFocus);
        setMinimumHeight(112);
        setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Preferred);
        auto *column = new QVBoxLayout(this);
        column->setContentsMargins(16, 50, 16, 14);
        column->setSpacing(4);
        QLabel *title = KokageUi::text(name, Tokens::subtitle);
        QLabel *body = note(description);
        for (QLabel *label : {title, body}) label->setAttribute(Qt::WA_TransparentForMouseEvents);
        column->addWidget(title);
        column->addWidget(body);
        auto *tags = new QHBoxLayout;
        tags->setSpacing(6);
        current = new Tag(QStringLiteral("사용 중"), Tone::Accent);
        recommended = new Tag(QStringLiteral("기기 추천"), Tone::Success);
        for (auto *tag : {current, recommended}) {
            auto policy = tag->sizePolicy();
            policy.setRetainSizeWhenHidden(true);
            tag->setSizePolicy(policy);
            tag->hide();
        }
        tags->addWidget(current);
        tags->addWidget(recommended);
        tags->addStretch();
        column->addStretch();
        column->addLayout(tags);
    }
    QString mode() const { return mode_; }
    Tag *current;
    Tag *recommended;
protected:
    bool event(QEvent *event) override {
        if (event->type() == QEvent::HoverEnter || event->type() == QEvent::HoverLeave) update();
        return QAbstractButton::event(event);
    }
    void paintEvent(QPaintEvent *) override {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        const auto &c = colors(this);
        const bool selected = isChecked();
        const QColor border = rgb(selected ? c.accent : (underMouse() && isEnabled()) ? c.strokeStrong : c.border);
        const double stroke = selected ? 1.5 : 1;
        painter.setPen(QPen(border, stroke));
        painter.setBrush(rgb(c.surface));
        painter.drawRoundedRect(QRectF(rect()).adjusted(stroke / 2, stroke / 2, -stroke / 2, -stroke / 2), Tokens::radiusCard, Tokens::radiusCard);
        painter.setPen(Qt::NoPen);
        painter.setBrush(rgb(selected ? c.selection : c.surfaceSunken));
        painter.drawRoundedRect(QRectF(16, 14, 28, 28), 8, 8);
        paintIcon(painter, icon_, QRectF(20, 18, 20, 20), rgb(!isEnabled() ? c.disabled : selected ? c.accent : c.iconBase));
        if (selected) {
            painter.setBrush(rgb(c.accent));
            painter.drawEllipse(QPointF(width() - 20, 20), 9, 9);
            painter.setPen(QPen(rgb(c.onAccent), 2, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
            const QPointF tick[3] = {QPointF(width() - 24, 20), QPointF(width() - 21.2, 22.8), QPointF(width() - 16.2, 17.4)};
            painter.drawPolyline(tick, 3);
        }
        if (keyboardFocus(this)) paintFocusRing(painter, rect(), Tokens::radiusCard, rgb(c.focus));
    }
private:
    QString mode_;
    QString icon_;
};

// Theme choice tile with a miniature window preview drawn from the tokens.
class ThemeTile final : public QAbstractButton {
public:
    ThemeTile(const QString &variant, const QString &label) : variant_(variant) {
        setCheckable(true);
        setText(label);
        setAccessibleName(label);
        setAttribute(Qt::WA_Hover);
        setCursor(Qt::PointingHandCursor);
        setFocusPolicy(Qt::StrongFocus);
        setFixedSize(196, 150);
        setFont(roleFont(font(), Tokens::label));
    }
protected:
    bool event(QEvent *event) override {
        if (event->type() == QEvent::HoverEnter || event->type() == QEvent::HoverLeave) update();
        return QAbstractButton::event(event);
    }
    void paintEvent(QPaintEvent *) override {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        const auto &c = colors(this);
        const auto &t = variant_ == QLatin1String("dark") ? Tokens::darkColors : Tokens::lightColors;
        const bool selected = isChecked();
        const QRectF preview(0, 0, width(), 112);
        painter.setPen(QPen(rgb(selected ? c.accent : underMouse() ? c.strokeStrong : c.border), selected ? 2 : 1));
        painter.setBrush(rgb(t.wall));
        painter.drawRoundedRect(preview.adjusted(1, 1, -1, -1), 10, 10);
        painter.setPen(Qt::NoPen);
        painter.setBrush(rgb(t.bar));
        painter.drawRect(QRectF(2, 2, width() - 4, 12).adjusted(8, 0, -8, 0));
        painter.setBrush(rgb(t.window));
        painter.drawRoundedRect(QRectF(18, 24, width() - 36, 76), 6, 6);
        painter.setBrush(rgb(t.surface));
        painter.drawRoundedRect(QRectF(66, 34, width() - 94, 26), 4, 4);
        painter.drawRoundedRect(QRectF(66, 66, width() - 94, 24), 4, 4);
        painter.setBrush(rgb(t.selection));
        painter.drawRoundedRect(QRectF(24, 34, 36, 10), 3, 3);
        painter.setBrush(rgb(t.accent));
        painter.drawRoundedRect(QRectF(width() - 64, 44, 26, 10), 3, 3);
        painter.setBrush(rgb(t.border));
        for (int i = 0; i < 3; ++i) painter.drawRoundedRect(QRectF(24, 50 + i * 12, 30, 6), 3, 3);
        painter.setPen(rgb(c.text));
        painter.setFont(font());
        painter.drawText(QRectF(28, 120, width() - 28, 24), Qt::AlignVCenter | Qt::AlignLeft, text());
        // Radio indicator
        painter.setPen(QPen(rgb(selected ? c.accent : c.strokeStrong), 1.5));
        painter.setBrush(rgb(c.surface));
        painter.drawEllipse(QPointF(9, 132), 8, 8);
        if (selected) {
            painter.setPen(Qt::NoPen);
            painter.setBrush(rgb(c.accent));
            painter.drawEllipse(QPointF(9, 132), 4.5, 4.5);
        }
        if (keyboardFocus(this)) paintFocusRing(painter, preview, 10, rgb(c.focus));
    }
private:
    QString variant_;
};

// Physical arrangement preview for the 디스플레이 page.
class ScreenPreview final : public QWidget {
public:
    ScreenPreview() { setMinimumSize(220, 124); setSizePolicy(QSizePolicy::Preferred, QSizePolicy::Fixed); }
protected:
    void paintEvent(QPaintEvent *) override {
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        const auto &c = colors(this);
        painter.setPen(Qt::NoPen);
        painter.setBrush(rgb(c.surfaceSunken));
        painter.drawRoundedRect(rect(), 8, 8);
        const auto screens = QGuiApplication::screens();
        QRect bounds;
        for (auto *screen : screens) bounds |= screen->geometry();
        if (bounds.isEmpty()) return;
        const double scale = qMin((width() - 48.0) / bounds.width(), (height() - 32.0) / bounds.height()) * 0.82;
        const QPointF origin((width() - bounds.width() * scale) / 2, (height() - bounds.height() * scale) / 2);
        int index = 1;
        for (auto *screen : screens) {
            const QRect g = screen->geometry().translated(-bounds.topLeft());
            const QRectF box(origin.x() + g.x() * scale + 3, origin.y() + g.y() * scale + 3, g.width() * scale - 6, g.height() * scale - 6);
            const bool primary = screen == QGuiApplication::primaryScreen();
            painter.setPen(QPen(rgb(primary ? c.accent : c.strokeStrong), 1.5));
            painter.setBrush(rgb(primary ? c.selection : c.surface));
            painter.drawRoundedRect(box, 6, 6);
            painter.setPen(rgb(c.text));
            painter.setFont(roleFont(font(), Tokens::title));
            painter.drawText(box.adjusted(0, 0, 0, -18), Qt::AlignCenter, QString::number(index++));
            painter.setPen(rgb(c.textSub));
            painter.setFont(roleFont(font(), Tokens::small));
            painter.drawText(box.adjusted(4, 22, -4, 0), Qt::AlignCenter,
                             QFontMetrics(painter.font()).elidedText(screen->name(), Qt::ElideRight, int(box.width()) - 8));
        }
    }
};

class Control final : public QMainWindow {
    NavSidebar *nav;
    QStackedWidget *pages;
    InfoBar *message;
    QWidget *messageHost;
    QStringList ids;
    QHash<QString, Area *> areas;
    QHash<QString, QProcess *> pending;
    QHash<QString, Button *> refreshButtons;
    QList<ModeCard *> profileButtons;
    Button *restoreProfile = nullptr;
    Area *profileArea = nullptr;
    QList<ThemeTile *> themeTiles;
    Segmented *scaleChoice = nullptr;
    QLabel *workArea = nullptr;
    InfoBar *scaleNote = nullptr;
    QLabel *updateCount = nullptr;
    QPointer<StatTile> updateTile;
    QString currentProfile;
    QHash<int, Tabs *> pageTabs;
    QString fixtures;
    // Sample-data and capture runs are read-only previews: every command that
    // could change the system (or launch a tool) is refused before it starts.
    bool sandbox = false;
    int refused = 0;
    int changing = 0;

    // ------------------------------------------------------------ actions
    void showMessage(Tone tone, const QString &title, const QString &body = {}) {
        message->setMessage(tone, title, body);
        messageHost->show();
    }
    bool available(const QString &program) const { return !findExecutable(program).isEmpty(); }
    bool guard(const QString &what) {
        if (!sandbox) return true;
        ++refused;
        showMessage(Tone::Warning, QStringLiteral("예시 데이터 모드 — 실행하지 않았습니다"), what);
        return false;
    }
    void launch(const QString &program, const QStringList &args = {}) {
        if (!guard(program)) return;
        // Re-evaluate the stock hardware condition after an adapter hotplug.
        if (program == "blueman-manager") QProcess::startDetached("systemctl", {"--user", "start", "mpris-proxy.service"});
        if (!available(program) || !QProcess::startDetached(program, args))
            showMessage(Tone::Danger, QStringLiteral("실행할 수 없습니다"), QStringLiteral("필요한 프로그램이 설치되지 않았거나 실행에 실패했습니다: ") + program);
    }
    Button *tool(const QString &label, const QString &program, const QStringList &args = {}, Variant variant = Variant::Secondary,
                 const QString &iconName = QStringLiteral("external")) {
        auto *button = new Button(label, variant, iconName);
        button->setEnabled(available(program));
        if (!button->isEnabled()) button->setToolTip(QStringLiteral("이 기능을 제공하는 프로그램(%1)이 설치되지 않았습니다.").arg(program));
        connect(button, &QPushButton::clicked, this, [=, this] { launch(program, args); });
        return button;
    }
    SettingRow *toolRow(const QString &title, const QString &description, const QString &program, const QStringList &args = {},
                        const QString &label = QStringLiteral("열기")) {
        auto *row = new SettingRow(title, description, tool(label, program, args));
        if (!available(program)) row->setDescription(QStringLiteral("이 기기에 %1이(가) 설치되어 있지 않습니다.").arg(program));
        return row;
    }
    void asyncCommand(const QString &program, const QStringList &args, std::function<void(bool, QString)> done) {
        if (!guard(program + QLatin1Char(' ') + args.join(QLatin1Char(' ')))) {
            QTimer::singleShot(0, this, [done] { done(false, QStringLiteral("예시 데이터 모드에서는 시스템을 바꾸지 않습니다.")); });
            return;
        }
        ++changing;
        auto *process = new QProcess(this);
        auto *timer = new QTimer(process);
        timer->setSingleShot(true);
        connect(timer, &QTimer::timeout, process, [process] { process->setProperty("timedOut", true); process->kill(); });
        connect(process, qOverload<int, QProcess::ExitStatus>(&QProcess::finished), this, [process, done, this](int code, QProcess::ExitStatus status) {
            const bool ok = code == 0 && status == QProcess::NormalExit && !process->property("timedOut").toBool();
            changing = qMax(0, changing - 1);
            done(ok, QString::fromUtf8(process->readAllStandardOutput() + process->readAllStandardError()));
            process->deleteLater();
        });
        connect(process, &QProcess::errorOccurred, this, [process, done, this](QProcess::ProcessError error) {
            if (error == QProcess::FailedToStart) {
                changing = qMax(0, changing - 1);
                done(false, QStringLiteral("프로그램을 실행할 수 없습니다."));
                process->deleteLater();
            }
        });
        timer->start(program == "kokage-azure" ? 40000 : 120000);
        process->start(program, args);
    }

    // ------------------------------------------------------------ storage (logic preserved from PR #10)
    void volumeAction(const QJsonObject &v, bool remove) {
        const auto device = v["device"].toString();
        if (!QRegularExpression("^/dev/[A-Za-z0-9_./-]+$").match(device).hasMatch() || device.contains("..")) return;
        if (!guard(QStringLiteral("udisksctl ") + device)) return;
        if (remove && !ask(this, DialogKind::Confirm, device + QStringLiteral("의 연결을 해제할까요?"),
                           QStringLiteral("열린 파일을 저장하고 이 장치를 쓰는 프로그램을 닫으세요."), QStringLiteral("마운트 해제"))) return;
        showMessage(Tone::Accent, QStringLiteral("장치 작업 중…"), QStringLiteral("권한이 필요하면 시스템 인증 창에서 확인하세요."));
        asyncCommand("udisksctl", {remove ? "unmount" : "mount", "--block-device", device}, [=, this](bool ok, QString output) {
            if (ok) showMessage(Tone::Success, remove ? QStringLiteral("마운트 해제 완료") : QStringLiteral("마운트 완료"),
                                remove ? QStringLiteral("장치의 다른 볼륨도 확인한 뒤 분리하세요.") : QString());
            else showMessage(Tone::Danger, QStringLiteral("장치 작업 실패 — 바꾸지 않았습니다"), output.left(500).trimmed());
            refresh("storage");
        });
    }
    void powerOff(const QJsonObject &v) {
        const auto device = v["device"].toString();
        if (v["system"].toBool() || !QRegularExpression("^/dev/[A-Za-z0-9_./-]+$").match(device).hasMatch() || device.contains("..")) return;
        if (!guard(QStringLiteral("udisksctl power-off ") + device)) return;
        if (!ask(this, DialogKind::Destructive, device + QStringLiteral("의 전원을 끌까요?"),
                 QStringLiteral("파일을 저장하고 이 장치의 모든 볼륨을 먼저 마운트 해제하세요. 사용 중이면 작업이 거부됩니다."), QStringLiteral("전원 끄기"))) return;
        asyncCommand("udisksctl", {"power-off", "--block-device", device}, [this](bool ok, QString output) {
            if (ok) showMessage(Tone::Success, QStringLiteral("안전 제거 완료"), QStringLiteral("장치를 분리할 수 있습니다."));
            else showMessage(Tone::Danger, QStringLiteral("안전 제거 실패"), output.left(500).trimmed());
            refresh("storage");
        });
    }
    static bool protectedMount(const QString &path) {
        return path == "/" || path == "/home" || path.startsWith("/boot") || path.startsWith("/usr") || path.startsWith("/var") || path == "/run"
            || path.startsWith("/run/live") || path == QDir::homePath() || QDir::homePath().startsWith(path + "/");
    }
    void renderStorage(Area *area, const QJsonObject &data) {
        const auto volumes = data["volumes"].toArray();
        if (data.contains("volumes") && volumes.isEmpty()) {
            auto *card = new Card;
            card->body()->addWidget(new StateView(StateView::Kind::Empty, QStringLiteral("표시할 저장장치가 없습니다"),
                                                  QStringLiteral("장치 연결과 드라이버 지원을 확인하세요."), true));
            area->box->addWidget(card);
        }
        for (const auto &value : volumes) {
            const auto v = value.toObject();
            const auto mounts = v["mounts"].toArray();
            const bool isUsb = v["removable"].toBool() || v["transport"].toString() == "usb";
            const QString model = v["model"].toString().trimmed();
            const QString title = (isUsb ? QStringLiteral("외장 · USB") : QStringLiteral("내부 저장장치")) + QStringLiteral(" · ") + v["device"].toString();
            auto *card = new Card(title, (model.isEmpty() ? QString() : model + QStringLiteral(" · ")) + sizeText(v["size"].toDouble(-1)) + QStringLiteral(" · ")
                                  + v["filesystem"].toString() + (v["readonly"].toBool() ? QStringLiteral(" · 읽기 전용") : QString()));
            bool protectedVolume = v["system"].toBool();
            for (const auto &pathValue : mounts) protectedVolume = protectedVolume || protectedMount(pathValue.toString());
            if (protectedVolume) card->addTrailing(new Tag(QStringLiteral("시스템"), Tone::Neutral));
            else if (isUsb) card->addTrailing(new Tag(QStringLiteral("USB"), Tone::Accent));
            if (v["available"].isDouble()) {
                const double total = qMax(1.0, v["total"].toDouble()), free = v["available"].toDouble();
                auto *line = new QHBoxLayout;
                line->addWidget(note(QStringLiteral("%1 남음").arg(sizeText(free)), Tokens::small));
                line->addStretch();
                line->addWidget(note(QStringLiteral("전체 %1").arg(sizeText(total)), Tokens::small));
                card->body()->addLayout(line);
                auto *bar = new ProgressBar(nullptr, free / total < 0.1 ? Tone::Warning : Tone::Accent);
                bar->setRange(0, 100);
                bar->setValue(qBound(0, int(100 * (1 - free / total)), 100));
                card->body()->addWidget(bar);
            }
            auto *buttons = new QHBoxLayout;
            buttons->setSpacing(8);
            for (const auto &pathValue : mounts) {
                const auto path = pathValue.toString();
                auto *open = tool(QStringLiteral("폴더 열기"), "kokage-files", {path}, Variant::Secondary, QStringLiteral("folder"));
                open->setToolTip(path);
                buttons->addWidget(open);
            }
            if (v["filesystem"].toString() != "파일시스템 없음" && v["filesystem"].toString() != "swap" && !protectedVolume) {
                auto *b = new Button(mounts.isEmpty() ? QStringLiteral("마운트") : QStringLiteral("마운트 해제"), Variant::Secondary,
                                     mounts.isEmpty() ? QStringLiteral("drive") : QStringLiteral("eject"));
                connect(b, &QPushButton::clicked, this, [=, this] { volumeAction(v, !mounts.isEmpty()); });
                buttons->addWidget(b);
            }
            if (isUsb && v["kind"].toString() == "disk" && !protectedVolume) {
                auto *eject = new Button(QStringLiteral("안전 제거 · 전원 끄기"), Variant::Secondary, QStringLiteral("power"));
                connect(eject, &QPushButton::clicked, this, [=, this] { powerOff(v); });
                buttons->addWidget(eject);
            }
            buttons->addStretch();
            if (!mounts.isEmpty()) {
                QStringList paths;
                for (const auto &p : mounts) paths << p.toString();
                card->body()->addWidget(note(paths.join(QStringLiteral(" · ")), Tokens::small));
            }
            card->body()->addLayout(buttons);
            area->box->addWidget(card);
        }
    }

    // ------------------------------------------------------------ renderers
    static Tone batteryTone(double percent) { return percent < 15 ? Tone::Danger : percent < 30 ? Tone::Warning : Tone::Accent; }

    void renderSystem(Area *area, const QJsonObject &data) {
        const auto rows = rowsOf(data, "시스템");
        const auto battery = rowsOf(data, "배터리");
        // Hero
        auto *hero = new Card;
        auto *heroRow = new QHBoxLayout;
        heroRow->setSpacing(16);
        auto *mark = new QLabel;
        QString tile = QStandardPaths::locate(QStandardPaths::GenericDataLocation, QStringLiteral("kokage/azure/app-tile.svg"));
        if (tile.isEmpty()) tile = QStandardPaths::locate(QStandardPaths::GenericDataLocation, QStringLiteral("kokage/azure/avatar-placeholder.svg"));
        QIcon logo(tile);
        if (logo.isNull()) logo = QIcon::fromTheme(QStringLiteral("preferences-system"));
        mark->setPixmap(logo.pixmap(QSize(72, 72), devicePixelRatioF()));
        mark->setFixedSize(72, 72);
        heroRow->addWidget(mark);
        auto *lines = new QVBoxLayout;
        lines->setSpacing(2);
        lines->addWidget(text(QStringLiteral("Kokage OS"), Tokens::title));
        QString os = QStringLiteral("Debian 13");
        QFile release(QStringLiteral("/etc/os-release"));
        if (release.open(QIODevice::ReadOnly)) {
            for (const auto &line : QString::fromUtf8(release.readAll()).split('\n'))
                if (line.startsWith("PRETTY_NAME=")) os = line.mid(12).remove('"');
        }
        lines->addWidget(note(os + QStringLiteral(" 기반 · LXQt + KWin (X11)"), Tokens::small));
        if (rows.contains("제조사 / 모델")) lines->addWidget(note(rows.value("제조사 / 모델"), Tokens::small));
        heroRow->addLayout(lines, 1);
        auto *copy = new Button(QStringLiteral("정보 복사"), Variant::Secondary, QStringLiteral("copy"));
        connect(copy, &QPushButton::clicked, this, [this, data] {
            QStringList summary{QStringLiteral("Kokage OS")};
            for (const auto &row : orderedRows(data, "시스템")) summary << row.first + QStringLiteral(": ") + row.second;
            QGuiApplication::clipboard()->setText(summary.join('\n'));
            showMessage(Tone::Success, QStringLiteral("시스템 정보를 복사했습니다"), QStringLiteral("MAC·IP 주소와 시리얼은 포함하지 않습니다."));
        });
        heroRow->addWidget(copy, 0, Qt::AlignVCenter);
        hero->body()->addLayout(heroRow);
        area->box->addWidget(hero);
        // Stats
        auto *stats = new FlowRow(180);
        auto *batteryTile = new StatTile(QStringLiteral("배터리"));
        bool ok = false;
        const double charge = QString(battery.value("충전량")).remove('%').toDouble(&ok);
        if (ok) batteryTile->setValue(QString::number(charge, 'f', 0), QStringLiteral("%"), battery.value("상태") +
                                      (battery.contains("순간 전력") && !battery.value("순간 전력").startsWith("정보") ? QStringLiteral(" · ") + battery.value("순간 전력").section(' ', 0, 1) : QString()),
                                      charge < 15 ? Tone::Danger : Tone::Neutral);
        else batteryTile->setValue(QStringLiteral("—"), {}, QStringLiteral("배터리 없음 · 정보 없음"));
        stats->addWidget(batteryTile);
        auto *storageTile = new StatTile(QStringLiteral("저장 공간"));
        const QStorageInfo root = QStorageInfo::root();
        if (root.isValid() && root.bytesTotal() > 0) {
            // Same units for both numbers (the live overlay is smaller than 2 GB).
            const QString free = sizeText(root.bytesAvailable());
            const bool low = root.bytesAvailable() < root.bytesTotal() / 10;
            storageTile->setValue(free.section(' ', 0, 0), free.section(' ', 1) + QStringLiteral(" 남음"),
                                  QStringLiteral("%1 중").arg(sizeText(root.bytesTotal())), low ? Tone::Warning : Tone::Neutral);
        } else storageTile->setValue(QStringLiteral("—"), {}, QStringLiteral("정보 없음"));
        stats->addWidget(storageTile);
        auto *memoryTile = new StatTile(QStringLiteral("메모리"));
        const QString memory = rows.value("메모리");
        memoryTile->setValue(memory.section(' ', 0, 0).isEmpty() ? QStringLiteral("—") : memory.section(' ', 0, 0), memory.section(' ', 1),
                             rows.contains("사용 가능한 메모리") ? QStringLiteral("사용 가능 ") + rows.value("사용 가능한 메모리") : QString());
        stats->addWidget(memoryTile);
        updateTile = new StatTile(QStringLiteral("업데이트"));
        updateTile->setValue(QStringLiteral("—"), {}, QStringLiteral("목록을 읽는 중…"));
        stats->addWidget(updateTile);
        countUpdates();
        area->box->addWidget(stats);
        // Hardware
        auto *hardware = new Card(QStringLiteral("하드웨어"));
        auto *list = new PropertyList;
        for (const auto &row : orderedRows(data, "시스템"))
            if (row.first != "운영체제") list->addRow(row.first, row.second);
        hardware->body()->addWidget(list);
        area->box->addWidget(hardware);
        if (data.contains("note")) area->box->addWidget(note(data["note"].toString()));
    }

    void renderDiagnostics(Area *area, const QJsonObject &data, const QJsonObject &recovery) {
        auto *summary = new Card(QStringLiteral("상태 확인"), QStringLiteral("서비스와 패키지 상태를 읽기만 합니다"));
        const auto checks = orderedRows(recovery, "복구 상태 확인");
        if (checks.isEmpty())
            summary->body()->addWidget(new StateView(StateView::Kind::Unsupported, QStringLiteral("상태를 읽지 못했습니다"),
                                                     recovery["error"].toString(QStringLiteral("새로 고침으로 다시 확인하세요.")), true));
        for (const auto &row : checks) {
            const bool fine = row.second.contains("없음");
            const bool failed = row.second.contains("실패");
            auto *line = new SettingRow(row.first, fine ? QString() : row.second.left(240),
                                        new Tag(fine ? QStringLiteral("정상") : failed ? QStringLiteral("조회 실패") : QStringLiteral("확인 필요"),
                                                fine ? Tone::Success : Tone::Warning));
            summary->addRow(line);
        }
        auto *report = tool(QStringLiteral("상세 진단 보고서"), "qterminal", {"-e", "kokage-diagnostics", "--interactive"}, Variant::Secondary, QStringLiteral("terminal"));
        summary->addTrailing(report);
        area->box->addWidget(summary);
        for (const auto &title : {QStringLiteral("전원 · GPU"), QStringLiteral("압축 메모리 · 기존 정책 유지")}) {
            const auto rows = orderedRows(data, title);
            if (rows.isEmpty()) continue;
            auto *card = new Card(title);
            auto *list = new PropertyList(nullptr, 150);
            for (const auto &row : rows) {
                const bool missing = row.second.contains("정보 없음") || row.second.contains("미지원") || row.second.contains("노출되지 않음");
                list->addRow(row.first, row.second, missing ? QStringLiteral("지원 안 됨") : QString(), Tone::Neutral);
            }
            card->body()->addWidget(list);
            area->box->addWidget(card);
        }
    }

    void renderPower(Area *area, const QJsonObject &data) {
        const auto battery = rowsOf(data, "배터리");
        bool ok = false;
        const double charge = QString(battery.value("충전량")).remove('%').toDouble(&ok);
        if (!ok) {
            auto *card = new Card(QStringLiteral("배터리"));
            card->body()->addWidget(new StateView(StateView::Kind::Unsupported, QStringLiteral("이 기기에서 배터리를 찾지 못했습니다"),
                                                  battery.value("지원 상태", QStringLiteral("데스크톱 PC이거나 기기가 배터리 정보를 제공하지 않습니다.")), true));
            area->box->addWidget(card);
            return;
        }
        auto *state = new Card(QStringLiteral("배터리"), battery.value("상태"));
        auto *percent = new QHBoxLayout;
        auto *big = text(QString::number(charge, 'f', 0), Tokens::metric);
        big->setWordWrap(false);
        percent->addWidget(big, 0, Qt::AlignBaseline);
        percent->addWidget(note(QStringLiteral("%"), Tokens::body), 0, Qt::AlignBaseline);
        percent->addStretch();
        if (battery.contains("순간 전력")) percent->addWidget(note(battery.value("순간 전력"), Tokens::small), 0, Qt::AlignBaseline);
        state->body()->addLayout(percent);
        auto *bar = new ProgressBar(nullptr, batteryTone(charge));
        bar->setRange(0, 100);
        bar->setValue(int(charge));
        state->body()->addWidget(bar);
        area->box->addWidget(state);
        auto *health = new Card(QStringLiteral("배터리 건강"), QStringLiteral("커널이 보고하는 값 · 충전 제한은 이 화면에서 바꾸지 않습니다"));
        auto *list = new PropertyList(nullptr, 150);
        for (const auto &row : orderedRows(data, "배터리"))
            if (row.first != "충전량" && row.first != "상태") list->addRow(row.first, row.second);
        health->body()->addWidget(list);
        area->box->addWidget(health);
    }

    void renderNetwork(Area *area, const QJsonObject &data) {
        const auto rows = rowsOf(data, "네트워크 장치");
        auto *network = new Card(QStringLiteral("네트워크"), QStringLiteral("NetworkManager 장치 요약"));
        network->addTrailing(tool(QStringLiteral("연결 설정"), "nm-connection-editor"));
        const QStringList devices = rows.value("연결 상태").split('\n', Qt::SkipEmptyParts);
        bool any = false;
        for (const auto &line : devices) {
            const auto parts = line.split(':');
            if (parts.size() < 3) continue;
            if (parts[1] == "loopback" || parts[1] == "lo") continue;
            any = true;
            const bool connected = parts[2].startsWith("연결됨");
            const bool unavailable = parts[2].contains("unavailable") || parts[2].contains("unmanaged");
            network->addRow(new SettingRow(parts[0], parts[1],
                                           new Tag(connected ? QStringLiteral("연결됨") : unavailable ? QStringLiteral("사용 불가") : QStringLiteral("연결 안 됨"),
                                                   connected ? Tone::Success : Tone::Neutral)));
        }
        if (!any)
            network->body()->addWidget(new StateView(StateView::Kind::Unsupported, QStringLiteral("네트워크 장치 정보를 읽지 못했습니다"),
                                                     devices.isEmpty() ? QStringLiteral("NetworkManager가 실행 중인지 확인하세요.") : devices.join(' '), true));
        area->box->addWidget(network);
        auto *bluetooth = new Card(QStringLiteral("Bluetooth"));
        const QString adapter = rows.value("Bluetooth");
        if (adapter.contains("감지됨")) {
            bluetooth->addTrailing(new Tag(QStringLiteral("어댑터 감지됨"), Tone::Success));
            bluetooth->addRow(toolRow(QStringLiteral("Bluetooth 장치"), QStringLiteral("페어링 · 연결 · 파일 보내기"), "blueman-manager"));
        } else {
            bluetooth->body()->addWidget(new StateView(StateView::Kind::Unsupported, QStringLiteral("Bluetooth 어댑터가 없습니다"),
                                                       adapter.isEmpty() ? QStringLiteral("드라이버 또는 하드웨어 스위치를 확인하세요.") : adapter, true));
        }
        area->box->addWidget(bluetooth);
        if (data.contains("note")) area->box->addWidget(note(data["note"].toString()));
    }

    void renderUpdates(Area *area, const QJsonObject &recovery) {
        auto *card = new Card(QStringLiteral("복구 상태"), QStringLiteral("중단된 설치와 실패한 서비스를 확인합니다"));
        for (const auto &row : orderedRows(recovery, "복구 상태 확인")) {
            const bool fine = row.second.contains("없음");
            card->addRow(new SettingRow(row.first, fine ? QString() : row.second.left(240),
                                        new Tag(fine ? QStringLiteral("정상") : QStringLiteral("확인 필요"), fine ? Tone::Success : Tone::Warning)));
        }
        if (recovery.contains("error"))
            card->body()->addWidget(new StateView(StateView::Kind::Error, QStringLiteral("상태를 읽지 못했습니다"), recovery["error"].toString(), true));
        area->box->addWidget(card);
    }

    void renderProfiles(const QJsonObject &data) {
        currentProfile = data["mode"].toString();
        const bool supported = !data["capabilities"].toObject()["effects"].isNull() && !data.contains("error");
        for (auto *button : std::as_const(profileButtons)) {
            button->setEnabled(supported && !data["pending_recovery"].toBool());
            button->setChecked(button->mode() == currentProfile);
            button->current->setVisible(button->isChecked());
            button->recommended->setVisible(button->mode() == data["recommendation"].toString());
        }
        if (restoreProfile) restoreProfile->setEnabled(supported && (data["can_restore"].toBool() || data["pending_recovery"].toBool()));
        profileArea->reset();
        if (data.contains("error")) {
            auto *card = new Card;
            card->body()->addWidget(new StateView(StateView::Kind::Unsupported, QStringLiteral("시스템 모드를 읽지 못했습니다"), data["error"].toString(), true));
            profileArea->box->addWidget(card);
            return;
        }
        const auto definitions = data["modes"].toObject();
        const auto recommended = data["recommendation"].toString();
        const auto recommendedLabel = definitions[recommended].toObject()["label"].toString(recommended);
        auto *advice = new InfoBar(Tone::Accent, QStringLiteral("이 기기 추천 · ") + recommendedLabel,
                                   data["recommendation_reason"].toString(QStringLiteral("추천은 자동으로 적용되지 않습니다. 사용자의 선택을 유지합니다.")));
        profileArea->box->addWidget(advice);
        if (data["pending_recovery"].toBool())
            profileArea->box->addWidget(new InfoBar(Tone::Warning, QStringLiteral("이전 적용이 중단됐습니다"), QStringLiteral("저장된 설정을 먼저 복원하세요.")));
        auto *details = new Card(QStringLiteral("감지된 하드웨어와 지원 범위"), QStringLiteral("하드웨어 전원 정책은 유지합니다 · 자동 모드 전환은 꺼져 있습니다"));
        details->body()->addWidget(note(data["hardware_summary"].toString(QStringLiteral("정보 없음")), Tokens::body));
        profileArea->box->addWidget(details);
    }

    void render(const QString &id, const QJsonObject &data, const QJsonObject &extra = {}) {
        if (id == "profiles") return renderProfiles(data);
        auto *area = areas.value(id);
        if (!area) return;
        area->reset();
        if (data.contains("error") && id != "updates" && id != "diagnostics") {
            auto *card = new Card;
            auto *state = new StateView(StateView::Kind::Error, QStringLiteral("정보를 읽지 못했습니다"), data["error"].toString(), true);
            connect(state->addAction(QStringLiteral("다시 시도")), &QPushButton::clicked, this, [this, id] { refresh(id); });
            card->body()->addWidget(state);
            area->box->addWidget(card);
            return;
        }
        if (id == "system") renderSystem(area, data);
        else if (id == "diagnostics") renderDiagnostics(area, data, extra);
        else if (id == "power") renderPower(area, data);
        else if (id == "network") renderNetwork(area, data);
        else if (id == "storage") renderStorage(area, data);
        else if (id == "updates") renderUpdates(area, data);
    }

    // ------------------------------------------------------------ collectors
    QString collectorFor(const QString &id) const {
        if (id == "storage" || id == "network" || id == "updates") return id;
        if (id == "profiles") return QStringLiteral("profiles");
        return QStringLiteral("hardware");
    }
    void showLoading(const QString &id) {
        auto *area = areas.value(id);
        if (!area || area->box->count()) return;
        auto *card = new Card;
        card->body()->addWidget(new StateView(StateView::Kind::Loading, QStringLiteral("정보를 모으는 중…"), {}, true));
        area->box->addWidget(card);
    }
    void collect(const QString &id, const QString &which, std::function<void(QJsonObject)> done) {
        if (!fixtures.isEmpty()) {
            QFile file(fixtures + QLatin1Char('/') + which + QStringLiteral(".json"));
            QJsonObject data{{"error", "예시 데이터가 없습니다."}};
            if (file.open(QIODevice::ReadOnly)) data = QJsonDocument::fromJson(file.readAll()).object();
            QTimer::singleShot(0, this, [done, data] { done(data); });
            return;
        }
        const QString key = id + QLatin1Char('/') + which;
        if (auto *running = pending.value(key)) { running->kill(); return; }
        auto *process = new QProcess(this);
        pending[key] = process;
        auto *timer = new QTimer(process);
        timer->setSingleShot(true);
        connect(timer, &QTimer::timeout, process, [process] { process->kill(); });
        connect(process, qOverload<int, QProcess::ExitStatus>(&QProcess::finished), this, [=, this](int code, QProcess::ExitStatus status) {
            pending.remove(key);
            const auto json = QJsonDocument::fromJson(process->readAllStandardOutput());
            done(code == 0 && status == QProcess::NormalExit && json.isObject() ? json.object()
                 : QJsonObject{{"error", "정보 수집을 중단했습니다. 연결·권한을 확인하고 새로 고침하세요."}});
            updateRefresh(id);
            process->deleteLater();
        });
        connect(process, &QProcess::errorOccurred, this, [=, this](QProcess::ProcessError error) {
            if (error != QProcess::FailedToStart) return;
            pending.remove(key);
            done({{"error", "정보 수집기를 실행할 수 없습니다."}});
            updateRefresh(id);
            process->deleteLater();
        });
        if (which == "profiles") process->start("kokage-profile", {"status"});
        else process->start("python3", {"/usr/lib/kokage/control-data.py", which});
        timer->start(12000);
        updateRefresh(id);
    }
    void updateRefresh(const QString &id) {
        auto *button = refreshButtons.value(id);
        if (!button) return;
        bool busy = false;
        for (auto it = pending.cbegin(); it != pending.cend(); ++it) busy = busy || it.key().startsWith(id + QLatin1Char('/'));
        button->setIconName(busy ? QStringLiteral("close") : QStringLiteral("refresh"));
        button->setToolTip(busy ? QStringLiteral("수집 취소") : QStringLiteral("새로 고침"));
        button->setAccessibleName(button->toolTip());
    }
    void refresh(const QString &id) {
        if (id == "system") {
            showLoading("system");
            showLoading("diagnostics");
            collect("system", "hardware", [this](QJsonObject hardware) {
                render("system", hardware);
                collect("system", "updates", [this, hardware](QJsonObject recovery) { render("diagnostics", hardware, recovery); });
            });
        } else if (id == "profiles") {
            collect(id, "profiles", [this](QJsonObject data) { render("profiles", data); });
        } else if (areas.contains(id)) {
            showLoading(id);
            collect(id, collectorFor(id), [this, id](QJsonObject data) { render(id, data); });
        }
        if (id == "updates") countUpdates();
    }
    void countUpdates() {
        auto report = [this](int count, const QString &state) {
            if (updateCount) updateCount->setText(count < 0 ? state : count ? QStringLiteral("마지막으로 받은 목록 기준 · 업데이트 %1개").arg(count)
                                                                       : QStringLiteral("마지막으로 받은 목록 기준 · 설치할 업데이트 없음"));
            if (updateTile) {
                if (count < 0) updateTile->setValue(QStringLiteral("—"), {}, state);
                else updateTile->setValue(QString::number(count), QStringLiteral("개"), count ? QStringLiteral("업데이트 페이지에서 설치") : QStringLiteral("최신 상태"),
                                          count ? Tone::Warning : Tone::Success);
            }
            if (count >= 0) nav->setBadge(ids.indexOf("updates"), count ? QString::number(count) : QString());
        };
        if (!fixtures.isEmpty()) {
            QFile file(fixtures + QStringLiteral("/upgradable.txt"));
            if (!file.open(QIODevice::ReadOnly)) return report(-1, QStringLiteral("예시 데이터 없음"));
            return report(QString::fromUtf8(file.readAll()).count(QStringLiteral("[upgradable from:")), {});
        }
        if (!available("apt")) return report(-1, QStringLiteral("APT를 찾을 수 없습니다"));
        if (updateCount) updateCount->setText(QStringLiteral("업데이트 목록을 읽는 중…"));
        if (pending.contains(QStringLiteral("apt"))) return;
        auto *process = new QProcess(this);
        pending[QStringLiteral("apt")] = process;
        auto env = QProcessEnvironment::systemEnvironment();
        env.insert("LC_ALL", "C");
        process->setProcessEnvironment(env);
        connect(process, qOverload<int, QProcess::ExitStatus>(&QProcess::finished), this, [this, process, report](int code, QProcess::ExitStatus) {
            pending.remove(QStringLiteral("apt"));
            const int count = QString::fromUtf8(process->readAllStandardOutput()).count(QStringLiteral("[upgradable from:"));
            report(code == 0 ? count : -1, QStringLiteral("목록을 읽지 못했습니다"));
            process->deleteLater();
        });
        connect(process, &QProcess::errorOccurred, this, [this, process, report](QProcess::ProcessError error) {
            if (error != QProcess::FailedToStart) return;
            pending.remove(QStringLiteral("apt"));
            report(-1, QStringLiteral("목록을 읽지 못했습니다"));
            process->deleteLater();
        });
        // Read-only: lists what APT already knows from its last download; fetches nothing.
        process->start("apt", {"list", "--upgradable"});
    }

    // ------------------------------------------------------------ pages
    Page *addPage(const QString &id, const QString &iconName, const QString &navLabel, const QString &title, const QString &subtitle,
                  PageHeader **headerOut = nullptr, bool refreshable = false) {
        ids << id;
        nav->addItem(iconName, navLabel, title);
        auto *page = new Page;
        auto *header = new PageHeader(title, subtitle);
        page->setHeader(header);
        if (refreshable) {
            auto *button = new Button({}, Variant::Subtle, QStringLiteral("refresh"));
            button->setToolTip(QStringLiteral("새로 고침"));
            button->setAccessibleName(QStringLiteral("새로 고침"));
            connect(button, &QPushButton::clicked, this, [this, id] { refresh(id); });
            refreshButtons[id] = button;
            header->addAction(button);
        }
        if (headerOut) *headerOut = header;
        pages->addWidget(page);
        return page;
    }
    Area *addArea(const QString &id, QVBoxLayout *into) {
        auto *area = new Area;
        areas[id] = area;
        into->addWidget(area);
        return area;
    }

    void buildSystem() {
        auto *page = addPage("system", "info", "시스템 정보", "시스템 정보 · 진단", {}, nullptr, true);
        auto *tabs = new Tabs({QStringLiteral("정보"), QStringLiteral("진단")});
        auto *stack = new QStackedWidget;
        auto *info = new QWidget, *diag = new QWidget;
        for (auto *w : {info, diag}) {
            auto *box = new QVBoxLayout(w);
            box->setContentsMargins(0, 0, 0, 0);
            box->setSpacing(16);
            stack->addWidget(w);
        }
        addArea("system", static_cast<QVBoxLayout *>(info->layout()));
        addArea("diagnostics", static_cast<QVBoxLayout *>(diag->layout()));
        tabs->onChanged = [stack](int index) { stack->setCurrentIndex(index); };
        pageTabs[pages->count() - 1] = tabs;
        page->content()->addWidget(tabs);
        page->content()->addWidget(stack);
        page->finish();
    }

    void buildProfiles() {
        auto *page = addPage("profiles", "gauge", "시스템 모드", "시스템 모드", QStringLiteral("화면 효과 · 반응속도 · 선택 기능"), nullptr, true);
        const QList<QStringList> modes = {
            {"balanced", "균형 · Balanced", "기본 모드 · 자연스러운 효과와 반응속도", "gauge"},
            {"performance", "빠른 반응 · Performance", "짧은 애니메이션 · 하드웨어 성능 정책은 별도", "bolt"},
            {"eco", "에너지 효율 · Eco", "움직임과 효과를 절제합니다. 실제 소비전력은 기기별 측정이 필요합니다.", "leaf"},
            {"lite", "자원 절약 · Lite", "선택적 메뉴 연동과 화면 효과를 줄여 메모리를 확보합니다. 필수 기능은 유지합니다.", "memory"}};
        auto *grid = new QGridLayout;
        grid->setSpacing(16);
        int index = 0;
        for (const auto &mode : modes) {
            auto *card = new ModeCard(mode[0], mode[1], mode[2], mode[3]);
            card->setEnabled(false);
            profileButtons.append(card);
            grid->addWidget(card, index / 2, index % 2);
            ++index;
            connect(card, &QAbstractButton::clicked, this, [this, card] {
                const QString mode = card->mode();
                if (currentProfile == mode) { card->setChecked(true); return; }
                for (auto *button : std::as_const(profileButtons)) button->setEnabled(false);
                showMessage(Tone::Accent, QStringLiteral("모드를 적용하는 중…"));
                asyncCommand("kokage-profile", {"set", mode}, [this](bool ok, QString output) {
                    const auto data = QJsonDocument::fromJson(output.toUtf8()).object();
                    if (ok) showMessage(Tone::Success, data["message"].toString(QStringLiteral("모드를 적용했습니다")));
                    else showMessage(Tone::Danger, QStringLiteral("모드를 적용하지 못했습니다 — 바꾸지 않았습니다"), data["error"].toString());
                    refresh("profiles");
                });
            });
        }
        page->content()->addLayout(grid);
        profileArea = new Area;
        page->content()->addWidget(profileArea);
        auto *restoreRow = new QHBoxLayout;
        restoreProfile = new Button(QStringLiteral("변경 전 화면 효과 설정 복원"), Variant::Secondary, QStringLiteral("refresh"));
        restoreProfile->setEnabled(false);
        restoreRow->addWidget(restoreProfile);
        restoreRow->addStretch();
        page->content()->addLayout(restoreRow);
        connect(restoreProfile, &QPushButton::clicked, this, [this] {
            if (!guard(QStringLiteral("kokage-profile restore"))) return;
            if (!ask(this, DialogKind::Confirm, QStringLiteral("변경 전 설정으로 돌아갈까요?"),
                     QStringLiteral("저장된 화면 효과와 선택 기능으로 돌아갑니다. 적용 후 다른 앱에서 바꾼 설정은 덮어쓰지 않습니다."), QStringLiteral("복원"))) return;
            asyncCommand("kokage-profile", {"restore"}, [this](bool ok, QString output) {
                const auto data = QJsonDocument::fromJson(output.toUtf8()).object();
                if (ok) showMessage(Tone::Success, QStringLiteral("이전 설정으로 돌아갔습니다"), data["message"].toString());
                else showMessage(Tone::Danger, QStringLiteral("복원할 수 없습니다"), data["error"].toString());
                refresh("profiles");
            });
        });
        page->finish();
    }

    void buildPower() {
        auto *page = addPage("power", "battery", "배터리 · 전원", "배터리 · 전원", {}, nullptr, true);
        addArea("power", page->content());
        auto *sleep = new Card(QStringLiteral("절전 · 잠금"), QStringLiteral("세부 값은 LXQt 전원 관리에서 바꿉니다"));
        sleep->addRow(toolRow(QStringLiteral("자동 잠금 · 절전 · 덮개 닫기"), QStringLiteral("화면 끄기 · 절전까지의 시간 · 전원 단추 동작"),
                              "lxqt-config-powermanagement"));
        page->content()->addWidget(sleep);
        page->finish();
    }

    void buildNetwork() {
        auto *page = addPage("network", "wifi", "네트워크", "네트워크 · Bluetooth", {}, nullptr, true);
        addArea("network", page->content());
        page->finish();
    }

    QString azureVariant() const {
        QFile file(QDir::homePath() + QStringLiteral("/.config/kokage/azure.json"));
        if (file.open(QIODevice::ReadOnly)) {
            const auto variant = QJsonDocument::fromJson(file.readAll()).object()["variant"].toString();
            if (variant == "light" || variant == "dark") return variant;
        }
        return isDark(this) ? QStringLiteral("dark") : QStringLiteral("light");
    }
    double azureScale() const {
        QFile file(QDir::homePath() + QStringLiteral("/.config/kokage/azure.json"));
        if (file.open(QIODevice::ReadOnly)) {
            const double scale = QJsonDocument::fromJson(file.readAll()).object()["scale"].toDouble(0);
            if (scale > 0) return scale;
        }
        return QGuiApplication::primaryScreen() ? qRound(QGuiApplication::primaryScreen()->logicalDotsPerInch() / 96.0 * 4) / 4.0 : 1;
    }
    void updateWorkArea(double scale) {
        auto *screen = QGuiApplication::primaryScreen();
        if (!screen || !workArea) return;
        const QSize physical = screen->geometry().size() * screen->devicePixelRatio() * (screen->logicalDotsPerInch() / 96.0);
        const QSize logical(qRound(physical.width() / scale), qRound(physical.height() / scale));
        workArea->setText(QStringLiteral("%1 × %2").arg(logical.width()).arg(logical.height()));
        const bool tight = logical.height() < 700;
        scaleNote->setMessage(tight ? Tone::Warning : Tone::Accent,
                              tight ? QStringLiteral("작업 공간이 %1 × %2로 좁아집니다").arg(logical.width()).arg(logical.height())
                                    : QStringLiteral("모든 화면에 같은 배율이 적용됩니다 (X11)"),
                              tight ? QStringLiteral("일부 창의 아래쪽이 도크에 가까워질 수 있습니다. 설정 창은 작업 공간에 맞춰 줄어듭니다.")
                                    : QStringLiteral("바꾼 배율은 다시 로그인하면 적용됩니다."));
    }

    void buildDisplay() {
        PageHeader *header = nullptr;
        auto *page = addPage("display", "display", "디스플레이", "디스플레이 · 배율", QStringLiteral("해상도 · 배율 · 밝기"), &header);
        header->addAction(tool(QStringLiteral("화면 배치 도구"), "lxqt-config-monitor"));
        auto *screenCard = new Card(QStringLiteral("화면"));
        const auto screens = QGuiApplication::screens();
        auto *row = new QHBoxLayout;
        row->setSpacing(16);
        auto *preview = new ScreenPreview;
        preview->setFixedWidth(260);
        row->addWidget(preview);
        auto *props = new QVBoxLayout;
        props->setSpacing(0);
        auto *primary = QGuiApplication::primaryScreen();
        auto value = [](const QString &v) { auto *l = text(v); l->setWordWrap(false); return l; };
        if (primary) {
            const QSize pixels = primary->geometry().size() * primary->devicePixelRatio();
            auto *r1 = new SettingRow(QStringLiteral("해상도"), {}, value(QStringLiteral("%1 × %2").arg(pixels.width()).arg(pixels.height())));
            auto *r2 = new SettingRow(QStringLiteral("새로 고침 빈도"), {}, value(QStringLiteral("%1 Hz").arg(qRound(primary->refreshRate()))));
            // Effective scale: Xft.dpi (logical DPI) times any Qt device pixel ratio.
            const double effective = primary->logicalDotsPerInch() / 96.0 * primary->devicePixelRatio();
            auto *r3 = new SettingRow(QStringLiteral("현재 배율"), {}, value(QStringLiteral("%1%").arg(qRound(effective * 100))));
            r1->setDivider(true);
            r2->setDivider(true);
            for (auto *r : {r1, r2, r3}) props->addWidget(r);
        }
        row->addLayout(props, 1);
        screenCard->body()->addLayout(row);
        screenCard->body()->addWidget(note(QStringLiteral("화면 %1개 · 해상도 · 방향 · 배치는 화면 배치 도구에서 바꿉니다.").arg(screens.size())));
        page->content()->addWidget(screenCard);

        auto *scaleCard = new Card(QStringLiteral("화면 배율"), QStringLiteral("모든 화면에 같은 배율 (X11) · 다시 로그인하면 적용"));
        const QList<double> scales{1, 1.25, 1.5, 2};
        scaleChoice = new Segmented({QStringLiteral("100%"), QStringLiteral("125%"), QStringLiteral("150%"), QStringLiteral("200%")});
        scaleChoice->setMinimumWidth(320);
        scaleChoice->setMaximumWidth(420);
        const bool kwin = QFileInfo::exists(QStringLiteral("/usr/share/kokage/kwin-session")) || !fixtures.isEmpty();
        const double current = azureScale();
        const int currentIndex = scales.indexOf(current);
        scaleChoice->setCurrentIndex(currentIndex < 0 ? 0 : currentIndex);
        for (int i : {1, 2}) scaleChoice->setItemEnabled(i, kwin);
        auto *scaleRow = new FlowRow(340);
        auto *choiceHost = new QWidget;
        auto *choiceBox = new QVBoxLayout(choiceHost);
        choiceBox->setContentsMargins(0, 0, 0, 0);
        choiceBox->addWidget(scaleChoice);
        choiceBox->addStretch();
        scaleRow->addWidget(choiceHost);
        auto *factsHost = new QWidget;
        auto *facts = new QGridLayout(factsHost);
        facts->setContentsMargins(0, 6, 0, 0);
        facts->setHorizontalSpacing(24);
        facts->setVerticalSpacing(8);
        auto *workLabel = note(QStringLiteral("작업 공간"), Tokens::body);
        auto *adviceLabel = note(QStringLiteral("권장"), Tokens::body);
        workArea = text({});
        auto *advice = text(QStringLiteral("세로 1600px 이상 화면은 150%"));
        for (auto *label : {workLabel, adviceLabel, workArea, advice}) label->setWordWrap(false);
        facts->addWidget(workLabel, 0, 0);
        facts->addWidget(workArea, 0, 1);
        facts->addWidget(adviceLabel, 1, 0);
        facts->addWidget(advice, 1, 1);
        facts->setColumnStretch(2, 1);
        scaleRow->addWidget(factsHost);
        scaleCard->body()->addWidget(scaleRow);
        scaleNote = new InfoBar(Tone::Accent, {});
        scaleCard->body()->addWidget(scaleNote);
        updateWorkArea(scales.value(scaleChoice->currentIndex(), 1));
        scaleChoice->onChanged = [this, scales](int index) {
            const double scale = scales.value(index, 1);
            updateWorkArea(scale);
            scaleChoice->setEnabled(false);
            asyncCommand("kokage-azure", {azureVariant(), "--scale", QString::number(scale)}, [this, scale](bool ok, QString output) {
                scaleChoice->setEnabled(true);
                if (ok) showMessage(Tone::Success, QStringLiteral("배율 %1%를 저장했습니다").arg(qRound(scale * 100)), QStringLiteral("다시 로그인하면 모든 앱에 적용됩니다."));
                else {
                    showMessage(Tone::Danger, QStringLiteral("배율을 바꾸지 못했습니다 — 바꾸지 않았습니다"), output.left(300).trimmed());
                    const int previous = QList<double>{1, 1.25, 1.5, 2}.indexOf(azureScale());
                    scaleChoice->setCurrentIndex(previous < 0 ? 0 : previous);
                    updateWorkArea(azureScale());
                }
            });
        };
        page->content()->addWidget(scaleCard);

        auto *brightness = new Card(QStringLiteral("밝기"), QStringLiteral("지원되는 밝기 장치만 조절할 수 있습니다"));
        brightness->addRow(toolRow(QStringLiteral("화면 밝기"), QStringLiteral("내장 화면 백라이트"), "lxqt-config-brightness"));
        page->content()->addWidget(brightness);
        page->finish();
    }

    void buildSound() {
        auto *page = addPage("audio", "sound", "소리", "소리", QStringLiteral("출력 · 입력 장치"));
        auto *card = new Card(QStringLiteral("출력 · 입력"), QStringLiteral("PipeWire 장치와 음량"));
        card->addRow(toolRow(QStringLiteral("출력 · 입력 · 마이크"), QStringLiteral("장치 선택 · 앱별 음량 · 입력 레벨"), "pavucontrol-qt"));
        page->content()->addWidget(card);
        page->finish();
    }

    void buildInput() {
        auto *page = addPage("input", "keyboard", "입력 장치", "키보드 · 마우스 · 터치패드", {});
        auto *devices = new Card(QStringLiteral("장치"));
        devices->addRow(toolRow(QStringLiteral("키보드 · 마우스 · 터치패드"), QStringLiteral("반복 속도 · 포인터 속도 · 탭으로 클릭"), "lxqt-config-input"));
        page->content()->addWidget(devices);
        auto *ime = new Card(QStringLiteral("한국어 입력"), QStringLiteral("Fcitx5"));
        ime->addRow(toolRow(QStringLiteral("입력기 설정"), QStringLiteral("입력 방식 · 전환 키 · 후보 창"), "fcitx5-config-qt"));
        page->content()->addWidget(ime);
        page->finish();
    }

    void buildStorage() {
        PageHeader *header = nullptr;
        auto *page = addPage("storage", "drive", "내 컴퓨터", "내 컴퓨터", QStringLiteral("저장장치 · 마운트 · 안전 제거"), &header, true);
        header->addAction(tool(QStringLiteral("파일에서 열기"), "kokage-files", {"computer:///"}, Variant::Secondary, QStringLiteral("folder")));
        addArea("storage", page->content());
        page->content()->addWidget(note(QStringLiteral("마운트와 안전 제거는 UDisks2/Polkit를 사용합니다. 루트·홈·시스템 볼륨은 이 화면에서 해제하지 않습니다.")));
        page->finish();
    }

    void buildAppearance() {
        auto *page = addPage("appearance", "palette", "개인화", "개인화", QStringLiteral("색 모드 · 글꼴 · 아이콘"));
        auto *theme = new Card(QStringLiteral("색 모드"), QStringLiteral("바꾸기 전 설정은 자동으로 백업합니다"));
        auto *tiles = new QHBoxLayout;
        tiles->setSpacing(16);
        const QString variant = azureVariant();
        for (const auto &choice : {QPair<QString, QString>{"light", "Azure Light"}, QPair<QString, QString>{"dark", "Azure Dark"}}) {
            auto *tile = new ThemeTile(choice.first, choice.second);
            tile->setChecked(choice.first == variant);
            themeTiles.append(tile);
            tiles->addWidget(tile);
            connect(tile, &QAbstractButton::clicked, this, [this, tile, choice] {
                for (auto *t : std::as_const(themeTiles)) t->setChecked(t == tile);
                for (auto *t : std::as_const(themeTiles)) t->setEnabled(false);
                showMessage(Tone::Accent, QStringLiteral("%1 적용 중…").arg(choice.second));
                asyncCommand("kokage-azure", {choice.first}, [this, choice](bool ok, QString output) {
                    for (auto *t : std::as_const(themeTiles)) t->setEnabled(true);
                    if (ok) showMessage(Tone::Success, QStringLiteral("%1을 적용했습니다").arg(choice.second), output.trimmed().left(200));
                    else showMessage(Tone::Danger, QStringLiteral("적용하지 못했습니다 — 바꾸지 않았습니다"), output.trimmed().left(300));
                });
            });
        }
        tiles->addStretch();
        theme->body()->addLayout(tiles);
        page->content()->addWidget(theme);
        auto *more = new Card(QStringLiteral("글꼴 · 아이콘"));
        more->addRow(toolRow(QStringLiteral("글꼴 · 아이콘 · Qt / GTK 스타일"), QStringLiteral("기본 글꼴은 Pretendard입니다"), "lxqt-config-appearance"));
        auto *scale = new Button(QStringLiteral("디스플레이 · 배율"), Variant::Secondary, QStringLiteral("chevron-right"));
        connect(scale, &QPushButton::clicked, this, [this] { nav->setCurrentIndex(ids.indexOf("display")); pages->setCurrentIndex(ids.indexOf("display")); });
        more->addRow(new SettingRow(QStringLiteral("화면 배율"), QStringLiteral("디스플레이 페이지로 옮겼습니다"), scale));
        page->content()->addWidget(more);
        page->content()->addWidget(note(QStringLiteral("로그인 화면은 시스템 기본 Azure Dark를 사용합니다. OLED의 전력 효과는 실제 노트북에서 따로 측정해야 합니다.")));
        page->finish();
    }

    void buildApps() {
        auto *page = addPage("apps", "grid", "기본 앱", "기본 앱", QStringLiteral("Kokage에 들어 있는 앱"));
        auto *card = new Card;
        const QList<QStringList> apps = {{"파일", "kokage-files", "folder"}, {"문서 · KWrite", "kokage-notes", "file"},
                                         {"사진 · LXImage-Qt", "lximage-qt", "image"}, {"PDF · qpdfview", "qpdfview", "file"},
                                         {"압축 · LXQt Archiver", "lxqt-archiver", "package"}, {"터미널 · QTerminal", "qterminal", "terminal"},
                                         {"웹 · Firefox ESR", "firefox-esr", "globe"}, {"계산기 · Qalculate!", "qalculate-qt", "grid"},
                                         {"화면 캡처 · ScreenGrab", "screengrab", "image"}, {"동영상 · mpv", "mpv", "video"}};
        for (const auto &app : apps) {
            const QStringList args = app[1] == "mpv" ? QStringList{"--player-operation-mode=pseudo-gui"} : QStringList{};
            auto *row = new SettingRow(app[0], app[1], tool(QStringLiteral("열기"), app[1], args, Variant::Secondary, {}));
            if (!available(app[1])) row->setDescription(QStringLiteral("설치되지 않음"));
            card->addRow(row);
        }
        page->content()->addWidget(card);
        page->finish();
    }

    void buildAccounts() {
        auto *page = addPage("accounts", "person", "계정", "사용자 계정", {});
        auto *me = new Card;
        auto *row = new QHBoxLayout;
        row->setSpacing(16);
        QString login = qEnvironmentVariable("USER"), full;
        if (const passwd *entry = getpwuid(getuid())) {
            login = QString::fromLocal8Bit(entry->pw_name);
            full = QString::fromLocal8Bit(entry->pw_gecos).section(',', 0, 0);
        }
        auto *avatar = new QLabel;
        const QPixmap face(QDir::homePath() + QStringLiteral("/.face"));
        if (!face.isNull()) avatar->setPixmap(face.scaled(56, 56, Qt::KeepAspectRatioByExpanding, Qt::SmoothTransformation));
        else {
            QPixmap fallback(QSize(56, 56) * devicePixelRatioF());
            fallback.setDevicePixelRatio(devicePixelRatioF());
            fallback.fill(Qt::transparent);
            QPainter painter(&fallback);
            painter.setRenderHint(QPainter::Antialiasing);
            painter.setPen(Qt::NoPen);
            painter.setBrush(rgb(colors(this).selection));
            painter.drawEllipse(QRectF(0, 0, 56, 56));
            paintIcon(painter, QStringLiteral("person"), QRectF(14, 14, 28, 28), rgb(colors(this).accent));
            painter.end();
            avatar->setPixmap(fallback);
        }
        avatar->setFixedSize(56, 56);
        row->addWidget(avatar);
        auto *names = new QVBoxLayout;
        names->setSpacing(2);
        names->addWidget(text(full.isEmpty() ? login : full, Tokens::title));
        names->addWidget(note(login + QStringLiteral(" · 이 컴퓨터에 로그인한 계정"), Tokens::small));
        row->addLayout(names, 1);
        me->body()->addLayout(row);
        auto *password = tool(QStringLiteral("암호 바꾸기"), "qterminal", {"-e", "passwd"}, Variant::Secondary, QStringLiteral("lock"));
        me->addRow(new SettingRow(QStringLiteral("로그인 암호"), QStringLiteral("터미널에서 현재 암호를 확인한 뒤 바꿉니다 (PAM)"), password));
        page->content()->addWidget(me);
        auto *others = new Card(QStringLiteral("다른 사용자 · 자동 로그인"));
        others->body()->addWidget(new StateView(StateView::Kind::Unsupported, QStringLiteral("아직 이 화면에서 지원하지 않습니다"),
                                                QStringLiteral("사용자 추가와 자동 로그인은 보안 검토 뒤에 제공합니다."), true));
        page->content()->addWidget(others);
        page->finish();
    }

    void buildUpdates() {
        auto *page = addPage("updates", "refresh", "업데이트", "업데이트 · 소프트웨어", {}, nullptr, true);
        auto *software = new Card(QStringLiteral("업데이트"), QStringLiteral("공식 Debian Stable · 보안 저장소"));
        updateCount = text({});
        software->body()->addWidget(updateCount);
        auto *open = tool(QStringLiteral("소프트웨어 설치 · 보안 업데이트"), "synaptic-pkexec", {}, Variant::Primary, QStringLiteral("download"));
        auto *row = new QHBoxLayout;
        row->addWidget(open);
        row->addStretch();
        software->body()->addLayout(row);
        software->body()->addWidget(note(QStringLiteral("목록을 새로 고친 뒤 변경 내역을 확인해 적용하세요. 관리자 인증은 Polkit가 처리합니다. 설치 중에는 전원을 끄지 마세요.")));
        page->content()->addWidget(software);
        addArea("updates", page->content());
        auto *recovery = new Card(QStringLiteral("복구"));
        recovery->body()->addWidget(note(QStringLiteral("부팅 메뉴의 고급 옵션에서 이전 커널이나 복구 모드를 선택할 수 있습니다. 중요한 파일을 먼저 백업하고, 복구·재설치 전 대상 디스크를 확인하세요."), Tokens::body));
        page->content()->addWidget(recovery);
        page->finish();
    }

protected:
    void resizeEvent(QResizeEvent *event) override {
        QMainWindow::resizeEvent(event);
        nav->setCompact(event->size().width() < 760);
    }
    void changeEvent(QEvent *event) override {
        QMainWindow::changeEvent(event);
        if (event->type() == QEvent::ApplicationPaletteChange && centralWidget()) {
            applyAppearance(*this);
            update();
        }
    }
    void closeEvent(QCloseEvent *event) override {
        if (changing > 0) {
            showMessage(Tone::Warning, QStringLiteral("작업을 마무리하는 중입니다"), QStringLiteral("인증 창에서 취소하거나 완료 후 닫아주세요."));
            event->ignore();
            return;
        }
        QMainWindow::closeEvent(event);
    }

public:
    explicit Control(const QString &initial, const QString &fixtureDir, bool preview) : fixtures(fixtureDir), sandbox(preview || !fixtureDir.isEmpty()) {
        setWindowTitle(QStringLiteral("설정"));
        setWindowIcon(QIcon::fromTheme(QStringLiteral("preferences-system")));
        setMinimumSize(360, 300);
        auto *central = new QWidget;
        central->setObjectName(QStringLiteral("settingsRoot"));
        setCentralWidget(central);
        auto *outer = new QHBoxLayout(central);
        outer->setContentsMargins(0, 0, 0, 0);
        outer->setSpacing(0);
        nav = new NavSidebar;
        outer->addWidget(nav);
        auto *right = new QVBoxLayout;
        right->setContentsMargins(0, 0, 0, 0);
        right->setSpacing(0);
        message = new InfoBar(Tone::Accent, {});
        auto *close = message->addAction(QStringLiteral("닫기"));
        connect(close, &QPushButton::clicked, this, [this] { messageHost->hide(); });
        messageHost = new QWidget;
        auto *messageBox = new QHBoxLayout(messageHost);
        messageBox->setContentsMargins(Tokens::pageMargin, 12, Tokens::pageMargin, 0);
        messageBox->addWidget(message);
        message->show();
        messageHost->hide();
        right->addWidget(messageHost);
        pages = new QStackedWidget;
        right->addWidget(pages, 1);
        outer->addLayout(right, 1);

        nav->addSection(QStringLiteral("시스템"));
        buildSystem();
        buildProfiles();
        buildPower();
        nav->addSection(QStringLiteral("연결 · 장치"));
        buildNetwork();
        buildDisplay();
        buildSound();
        buildInput();
        buildStorage();
        nav->addSection(QStringLiteral("개인 설정"));
        buildAppearance();
        buildApps();
        buildAccounts();
        nav->addSection(QStringLiteral("관리"));
        buildUpdates();

        nav->onChanged = [this](int row) {
            pages->setCurrentIndex(row);
            messageHost->hide();
            refresh(ids.value(row));
        };
        auto *switchPane = new QShortcut(QKeySequence(Qt::Key_F6), this);
        connect(switchPane, &QShortcut::activated, this, [this] {
            auto focusFirst = [](QWidget *root) {
                for (auto *widget : root->findChildren<QWidget *>())
                    if (widget->isVisible() && widget->isEnabled() && (widget->focusPolicy() & Qt::TabFocus)) {
                        widget->setFocus(Qt::ShortcutFocusReason);
                        return;
                    }
            };
            focusFirst(nav->isAncestorOf(focusWidget()) ? pages->currentWidget() : static_cast<QWidget *>(nav));
        });
        // Old page ids keep working: hardware → system, audio for sound.
        QString start = initial == "hardware" ? QStringLiteral("system") : initial;
        const int index = qMax(0, int(ids.indexOf(start)));
        nav->setCurrentIndex(index);
        pages->setCurrentIndex(index);
        refresh(ids.value(index));
        applyAppearance(*this);

        // Fit the work area (struts excluded) so the dock never covers the window.
        if (auto *screen = QGuiApplication::primaryScreen()) {
            const QRect work = screen->availableGeometry();
            const QSize size(qBound(360, work.width() - 48, 1180), qBound(300, work.height() - 40, 760));
            setGeometry(QStyle::alignedRect(Qt::LeftToRight, Qt::AlignCenter, size, work));
        }
    }
    void showPage(const QString &id) {
        const int index = ids.indexOf(id);
        if (index < 0) return;
        nav->setCurrentIndex(index);
        pages->setCurrentIndex(index);
        refresh(id);
    }
    QStringList pageIds() const { return ids; }
    // Presses every enabled button on every page; in sandbox mode none may run.
    static void collectButtons(QObject *root, QList<QAbstractButton *> &out) {
        for (auto *child : root->children()) {
            if (auto *button = dynamic_cast<QAbstractButton *>(child)) out.append(button);
            collectButtons(child, out);
        }
    }
    int pressEverything() {
        for (int i = 0; i < pages->count(); ++i) {
            pages->setCurrentIndex(i);
            QList<QAbstractButton *> buttons;
            collectButtons(pages->widget(i), buttons);
            int pressed = 0;
            for (auto *button : std::as_const(buttons))
                if (button->isEnabled()) { button->click(); ++pressed; }
            qInfo("page %s: %d buttons pressed", qPrintable(ids.value(i)), pressed);
        }
        return refused;
    }
    bool sandboxed() const { return sandbox; }
    bool hasTabs() const { return pageTabs.contains(pages->currentIndex()); }
    void selectTab(int index) {
        if (auto *tabs = pageTabs.value(pages->currentIndex())) {
            tabs->setCurrentIndex(index);
            if (tabs->onChanged) tabs->onChanged(index);
        }
    }
    ~Control() override {
        for (auto *p : findChildren<QProcess *>()) {
            p->blockSignals(true);
            p->kill();
            p->waitForFinished(1000);
        }
    }
};

int main(int argc, char **argv) {
    QApplication app(argc, argv);
    app.setApplicationName("kokage-control");
    app.setOrganizationName("Kokage");
    app.setDesktopFileName("kokage-control");
    QCommandLineParser parser;
    parser.addHelpOption();
    parser.addOption({"page", "처음 열 설정 페이지", "page", "system"});
    // Development aids: sample data and page captures for design review in CI.
    parser.addOption({"sample-data", "수집기 대신 읽을 예시 JSON 폴더 (디자인 검토용)", "dir"});
    parser.addOption({"capture", "모든 페이지를 PNG로 저장하고 끝냄 (디자인 검토용)", "dir"});
    parser.addOption({"size", "창 크기 WxH (캡처용)", "size"});
    parser.addOption({"theme", "Azure light/dark 팔레트로 실행 (캡처용)", "variant"});
    parser.addOption({"sandbox-check", "예시 모드에서 모든 단추를 눌러 시스템 명령이 막히는지 확인"});
    parser.process(app);
    if (parser.isSet("theme")) {
        QApplication::setStyle(QStringLiteral("Fusion"));
        QPalette palette = QApplication::palette();
        if (parser.value("theme") == "dark") Tokens::darkPalette(palette);
        else Tokens::lightPalette(palette);
        QApplication::setPalette(palette);
        QFont font(QStringLiteral("Pretendard Variable"));
        font.setPointSizeF(Tokens::body.points);
        QApplication::setFont(font);
    }
    Control window(parser.value("page"), parser.value("sample-data"), parser.isSet("capture"));
    if (parser.isSet("sandbox-check")) {
        if (!window.sandboxed()) { qCritical("sandbox-check requires --sample-data or --capture"); return 2; }
        window.show();
        for (const auto &id : window.pageIds()) window.showPage(id);  // fill every collector area first
        QTimer::singleShot(800, &app, [&window] {
            const int refused = window.pressEverything();
            QTimer::singleShot(1500, [refused] { qInfo("sandbox: %d system actions refused", refused); QApplication::exit(refused > 0 ? 0 : 3); });
        });
        return app.exec();
    }
    if (parser.isSet("size")) {
        const auto parts = parser.value("size").split('x');
        if (parts.size() == 2) window.resize(parts[0].toInt(), parts[1].toInt());
    }
    window.show();
    if (parser.isSet("capture")) {
        const QString dir = parser.value("capture");
        QDir().mkpath(dir);
        auto ids = window.pageIds();
        auto *step = new int(0);
        auto *timer = new QTimer(&app);
        QObject::connect(timer, &QTimer::timeout, &app, [&window, ids, step, dir, timer] {
            const int page = *step / 2, tab = *step % 2;
            if (page >= ids.size()) { timer->stop(); QApplication::quit(); return; }
            if (tab == 0) window.showPage(ids[page]);
            else window.selectTab(1);
            QTimer::singleShot(150, &window, [&window, ids, page, tab, dir] {
                if (tab == 1 && !window.hasTabs()) return;
                window.grab().save(QStringLiteral("%1/%2%3.png").arg(dir, ids[page], tab ? QStringLiteral("-2") : QString()));
            });
            ++*step;
        });
        timer->start(400);
    }
    return app.exec();
}
