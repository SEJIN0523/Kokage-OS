// Kokage Control Center — on-demand Qt 6 settings hub built on the Kokage UI Kit.
// Authentication, storage, power and package operations stay with the existing
// system tools (UDisks2/Polkit, kokage-profile, kokage-azure, APT front ends).
// Collectors run only when a page is shown or refreshed; nothing polls.
#include <QDateTime>
#include <QImageReader>
#include <QSettings>
#include <QStandardPaths>
#include <QtWidgets>
#include "kit.h"
#include "widgets.h"
#include "security-page.h"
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

// One theme family, previewed in the chosen mode with its real tokens:
// wallpaper, a window with sidebar/cards/accent button, and the taskbar.
class FamilyTile final : public QAbstractButton {
public:
    explicit FamilyTile(const QString &family) : family_(family) {
        setCheckable(true);
        setAttribute(Qt::WA_Hover);
        setCursor(Qt::PointingHandCursor);
        setFocusPolicy(Qt::StrongFocus);
        if (family_=="lumen" || family_=="shizuku") {
            setSizePolicy(QSizePolicy::Expanding,QSizePolicy::Fixed);
            setMinimumWidth(196);
            setFixedHeight(217);
        } else setFixedSize(212,178);
        setFont(roleFont(font(), Tokens::label));
        setMode(QStringLiteral("light"));
    }
    QString family() const { return family_; }
    void setMode(const QString &mode) {
        if (mode_ == mode && theme_) return;
        mode_ = mode;
        if (family_ == QStringLiteral("lumen") || family_ == QStringLiteral("shizuku")) {
            QImageReader image(QStringLiteral("/usr/share/backgrounds/kokage/%1-%2.png").arg(family_, mode));
            image.setScaledSize(QSize(420, 263));
            wallpaper_ = QPixmap::fromImage(image.read());
        }
        for (const auto &theme : Tokens::themes)
            if (family_ == QLatin1String(theme.family) && mode == QLatin1String(theme.variant)) theme_ = &theme;
        if (theme_) {
            setText(QString::fromUtf8(theme_->nameKo));
            setAccessibleName(QString::fromUtf8(theme_->nameKo) + QStringLiteral(" 테마"));
            setToolTip(QString::fromUtf8(theme_->summary));
        }
        update();
    }
protected:
    bool event(QEvent *event) override {
        if (event->type() == QEvent::HoverEnter || event->type() == QEvent::HoverLeave) update();
        return QAbstractButton::event(event);
    }
    void paintEvent(QPaintEvent *) override {
        if (!theme_) return;
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        const auto &c = colors(this);
        const auto &t = *theme_->colors;
        const bool selected = isChecked();
        const QRectF preview(1,1,width()-2,wallpaper_.isNull() ? 120 : 159);
        painter.setPen(QPen(rgb(selected ? c.accent : underMouse() ? c.strokeStrong : c.border), selected ? 2 : 1));
        if (!wallpaper_.isNull()) {
            painter.save();
            QPainterPath shape;
            shape.addRoundedRect(preview, 10, 10);
            painter.setClipPath(shape);
            painter.setRenderHint(QPainter::SmoothPixmapTransform);
            QSizeF crop=preview.size();
            crop.scale(QSizeF(wallpaper_.size()),Qt::KeepAspectRatio);
            QRectF source(QPointF(0,0),crop);
            source.moveCenter(QRectF(wallpaper_.rect()).center());
            painter.drawPixmap(preview,wallpaper_,source);
            painter.restore();
            painter.setBrush(Qt::NoBrush);
            painter.drawRoundedRect(preview, 10, 10);
        } else {
            paintSample(painter, preview, t);
        }
        if (!wallpaper_.isNull()) {
            painter.setFont(roleFont(font(),Tokens::subtitle));
            painter.setPen(rgb(c.text));
            painter.drawText(QRectF(5,166,width()-44,22),Qt::AlignVCenter|Qt::AlignLeft,text());
            painter.setFont(roleFont(font(),Tokens::small));
            painter.setPen(rgb(c.textSub));
            painter.drawText(QRectF(5,190,width()-16,22),Qt::AlignLeft|Qt::AlignVCenter,
                painter.fontMetrics().elidedText(toolTip(),Qt::ElideRight,width()-16));
            if (selected) {
                painter.setPen(Qt::NoPen);painter.setBrush(rgb(c.accent));
                painter.drawEllipse(QPointF(width()-15,179),10,10);
                paintIcon(painter,QStringLiteral("check"),QRectF(width()-22,172,14,14),rgb(c.onAccent));
            }
            if (keyboardFocus(this)) paintFocusRing(painter,preview,10,rgb(c.focus));
            return;
        }
        // Name, summary and the radio mark.
        painter.setPen(QPen(rgb(selected ? c.accent : c.strokeStrong), 1.5));
        painter.setBrush(rgb(c.surface));
        painter.drawEllipse(QPointF(10, 138), 8, 8);
        if (selected) {
            painter.setPen(Qt::NoPen);
            painter.setBrush(rgb(c.accent));
            painter.drawEllipse(QPointF(10, 138), 4.5, 4.5);
        }
        painter.setPen(rgb(c.text));
        painter.setFont(font());
        painter.drawText(QRectF(26, 126, width() - 26, 24), Qt::AlignVCenter | Qt::AlignLeft, text());
        painter.setPen(rgb(c.textSub));
        painter.setFont(roleFont(font(), Tokens::small));
        painter.drawText(QRectF(26, 150, width() - 26, 22), Qt::AlignVCenter | Qt::AlignLeft,
                         painter.fontMetrics().elidedText(toolTip(), Qt::ElideRight, width() - 28));
        if (keyboardFocus(this)) paintFocusRing(painter, preview, 10, rgb(c.focus));
    }
private:
    void paintSample(QPainter &painter, const QRectF &preview, const Tokens::Colors &t) const {
        if (family_ == QLatin1String("heritage")) {
            // Hiyori's clear day: sky to morning light (kokage-theme-families.json).
            QLinearGradient sky(preview.topLeft(), preview.bottomRight());
            const bool dark = mode_ == QLatin1String("dark");
            sky.setColorAt(0, QColor(dark ? "#081430" : "#9FCDFF"));
            sky.setColorAt(0.55, QColor(dark ? "#15305C" : "#D9ECFF"));
            sky.setColorAt(1, QColor(dark ? "#3B4F8A" : "#FFF1DC"));
            painter.setBrush(sky);
        } else {
            painter.setBrush(rgb(t.wall));
        }
        painter.drawRoundedRect(preview, 10, 10);
        painter.setPen(Qt::NoPen);
        // Glow (wallpaper accent) and the window.
        QRadialGradient glow(preview.left() + 40, preview.bottom() - 30, 70);
        glow.setColorAt(0, QColor::fromRgba(t.accentDeco).lighter(120));
        glow.setColorAt(1, Qt::transparent);
        painter.setBrush(glow);
        painter.setOpacity(0.35);
        painter.drawRoundedRect(preview, 10, 10);
        painter.setOpacity(1);
        const QRectF window(16, 12, width() - 32, 78);
        painter.setBrush(rgb(t.window));
        painter.drawRoundedRect(window, 6, 6);
        painter.setBrush(rgb(t.selection));
        painter.drawRoundedRect(QRectF(window.left() + 6, window.top() + 8, 36, 9), 3, 3);
        painter.setBrush(rgb(t.border));
        for (int i = 0; i < 3; ++i) painter.drawRoundedRect(QRectF(window.left() + 6, window.top() + 24 + i * 12, 30, 5), 2.5, 2.5);
        painter.setBrush(rgb(t.surface));
        painter.drawRoundedRect(QRectF(window.left() + 50, window.top() + 8, window.width() - 58, 30), 4, 4);
        painter.drawRoundedRect(QRectF(window.left() + 50, window.top() + 44, window.width() - 58, 26), 4, 4);
        painter.setBrush(rgb(t.accent));
        painter.drawRoundedRect(QRectF(window.right() - 40, window.top() + 18, 28, 10), 3, 3);
        painter.setBrush(rgb(t.chip));
        painter.drawRoundedRect(QRectF(window.left() + 58, window.top() + 18, 40, 10), 3, 3);
        // Taskbar along the bottom with the active-app indicator.
        const QRectF bar(preview.left() + 1, preview.bottom() - 18, preview.width() - 2, 17);
        QPainterPath clip;
        clip.addRoundedRect(preview, 10, 10);
        painter.save();
        painter.setClipPath(clip);
        painter.setBrush(rgb(t.bar));
        painter.drawRect(bar);
        painter.setBrush(rgb(t.border));
        painter.drawRect(QRectF(bar.left(), bar.top(), bar.width(), 1));
        for (int i = 0; i < 4; ++i) {
            painter.setBrush(rgb(i == 0 ? t.accentDeco : t.strokeStrong));
            painter.drawRoundedRect(QRectF(bar.left() + 10 + i * 16, bar.top() + 4, 10, 10), 2.5, 2.5);
        }
        painter.setBrush(rgb(t.accentDeco));
        painter.drawRoundedRect(QRectF(bar.left() + 11, bar.bottom() - 2, 8, 2), 1, 1);
        painter.restore();
    }
    QPixmap wallpaper_;
    QString family_;
    QString mode_;
    const Tokens::Theme *theme_ = nullptr;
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
    NavSidebar *nav = nullptr;
    QScrollArea *navScroll = nullptr;
    QStackedWidget *pages;
    SecurityPage *securityPage = nullptr;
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
    // Backend slots (BACKENDS.md): page id -> status/set command. The page
    // shows real controls only when the command exists; otherwise only the
    // existing LXQt/PipeWire tool row, labelled as such.
    const QHash<QString, QString> backendPrograms{{"display", "kokage-display"}, {"audio", "kokage-audio"},
                                                  {"input", "kokage-input"}, {"power", "kokage-power"},
                                                  {"appearance", "kokage-taskbar"}, {"updates", "kokage-update"},
                                                  // v1 system slots inside existing pages (BACKENDS.md §5)
                                                  {"battery", "kokage-battery"}, {"wifi", "kokage-network"}};
    QHash<QString, Area *> backendAreas;
    Segmented *modeChoice = nullptr;
    QComboBox *wallpaperChoice = nullptr;
    QPushButton *resetTheme = nullptr;
    QPushButton *dockAction = nullptr;
    QPushButton *studioAction = nullptr;
    QLabel *currentTheme = nullptr;
    QList<FamilyTile *> familyTiles;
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
    void asyncCommand(const QString &program, const QStringList &args, std::function<void(bool, QString)> done,
                      const QByteArray &input = {}) {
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
        // Secrets (Wi-Fi passwords) go through standard input, never the command line.
        if (!input.isEmpty()) { process->write(input); process->closeWriteChannel(); }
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
        auto *network = new Card(QStringLiteral("네트워크 어댑터"), QStringLiteral("이 컴퓨터의 Wi-Fi · 유선 랜 장치"));
        network->addTrailing(tool(QStringLiteral("연결 설정"), "nm-connection-editor"));
        const QStringList devices = rows.value("연결 상태").split('\n', Qt::SkipEmptyParts);
        bool any = false;
        for (const auto &line : devices) {
            const auto parts = line.split(':');
            if (parts.size() < 3) continue;
            // Internal devices (loopback, Wi-Fi Direct p2p, bridges) mean nothing to users.
            if (parts[1] == "loopback" || parts[1] == "lo" || parts[1].contains("p2p") || parts[1] == "bridge" || parts[1] == "tun") continue;
            any = true;
            const bool connected = parts[2].startsWith("연결됨");
            const bool unavailable = parts[2].contains("unavailable") || parts[2].contains("unmanaged");
            const QString kind = parts[1] == "Wi-Fi" ? QStringLiteral("무선(Wi-Fi) 어댑터") : parts[1] == "유선" ? QStringLiteral("유선 랜 어댑터") : parts[1];
            network->addRow(new SettingRow(kind, QStringLiteral("장치 이름 ") + parts[0],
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
            QFile file(fixtures + QLatin1Char('/') + QString(which).remove(QStringLiteral("cmd:")) + QStringLiteral(".json"));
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
        if (which.startsWith(QStringLiteral("cmd:"))) process->start(which.mid(4), {"status"});
        else if (which == "profiles") process->start("kokage-profile", {"status"});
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
        if (id == "security" && securityPage) securityPage->refresh();
        if (backendAreas.contains(id) && backendAvailable(id)) {
            auto *area = backendAreas[id];
            if (!area->box->count()) {
                auto *card = new Card;
                card->body()->addWidget(new StateView(StateView::Kind::Loading, QStringLiteral("설정을 읽는 중…"), {}, true));
                area->box->addWidget(card);
            }
            collect(id, QStringLiteral("cmd:") + backendPrograms.value(id), [this, id](QJsonObject data) { renderBackend(id, data); });
        }
        // Extra backend slots that live inside another page (BACKENDS.md §5).
        if (id == "power") refresh("battery");
        if (id == "network") refresh("wifi");
    }

    // ------------------------------------------------------------ backend slots
    bool backendAvailable(const QString &id) const {
        const QString program = backendPrograms.value(id);
        if (program.isEmpty()) return false;
        if (!fixtures.isEmpty()) return QFile::exists(fixtures + QLatin1Char('/') + program + QStringLiteral(".json"));
        return available(program);
    }
    Area *addBackendArea(const QString &id, QVBoxLayout *into) {
        auto *area = new Area;
        backendAreas[id] = area;
        into->addWidget(area);
        return area;
    }
    // Fallback row: the existing tool, labelled honestly when no backend exists.
    SettingRow *fallbackRow(const QString &id, const QString &title, const QString &description, const QString &program) {
        auto *row = toolRow(title, backendAvailable(id) ? QStringLiteral("고급 설정 · ") + description
                                                        : description + QStringLiteral(" · 이 화면의 직접 조절은 아직 연결되지 않았습니다"), program);
        return row;
    }
    void backendSet(const QString &id, const QStringList &args, const QString &done) {
        asyncCommand(backendPrograms.value(id), args, [this, id, done](bool ok, QString output) {
            const auto data = QJsonDocument::fromJson(output.toUtf8()).object();
            if (ok) showMessage(Tone::Success, done);
            else if (data["code"].toString() == "PERMISSION")
                showMessage(Tone::Warning, QStringLiteral("권한이 필요합니다 — 바꾸지 않았습니다"), data["error"].toString());
            else showMessage(Tone::Danger, QStringLiteral("바꾸지 못했습니다 — 바꾸지 않았습니다"), data["error"].toString(output.left(300).trimmed()));
            refresh(id);
        });
    }
    // Slider that reports only user changes, after the user pauses (mouse or keys).
    Slider *liveSlider(int minimum, int maximum, int value, std::function<void(int)> changed) {
        auto *slider = new Slider;
        slider->setRange(minimum, maximum);
        slider->setValue(value);
        slider->setFixedWidth(220);
        auto *timer = new QTimer(slider);
        timer->setSingleShot(true);
        timer->setInterval(350);
        connect(slider, &QSlider::actionTriggered, timer, qOverload<>(&QTimer::start));
        connect(slider, &QSlider::sliderReleased, timer, qOverload<>(&QTimer::start));
        connect(timer, &QTimer::timeout, slider, [slider, changed] { changed(slider->value()); });
        return slider;
    }
    QWidget *withValue(QWidget *control, const QString &textValue) {
        auto *box = new QWidget;
        auto *row = new QHBoxLayout(box);
        row->setContentsMargins(0, 0, 0, 0);
        row->setSpacing(12);
        row->addWidget(control);
        auto *label = text(textValue);
        label->setWordWrap(false);
        label->setMinimumWidth(40);
        label->setAlignment(Qt::AlignRight | Qt::AlignVCenter);
        row->addWidget(label);
        if (auto *slider = dynamic_cast<QSlider *>(control))
            connect(slider, &QSlider::valueChanged, label, [label, textValue, slider](int v) {
                label->setText(textValue.endsWith('%') ? QStringLiteral("%1%").arg(v) : QString::number(v)); Q_UNUSED(slider); });
        return box;
    }
    Switch *liveSwitch(bool on, std::function<void(bool)> changed) {
        auto *toggle = new Switch;
        toggle->setChecked(on);
        connect(toggle, &QAbstractButton::clicked, toggle, [changed](bool checked) { changed(checked); });
        return toggle;
    }
    Dropdown *choice(const QList<QPair<QString, QString>> &items, const QString &current, std::function<void(QString)> changed) {
        auto *box = new Dropdown;
        for (const auto &item : items) box->addItem(item.second, item.first);
        const int index = box->findData(current);
        box->setCurrentIndex(index < 0 ? 0 : index);
        connect(box, qOverload<int>(&QComboBox::activated), box, [box, changed](int i) { changed(box->itemData(i).toString()); });
        return box;
    }
    void renderBackend(const QString &id, const QJsonObject &data) {
        auto *area = backendAreas.value(id);
        if (!area) return;
        area->reset();
        if (data.contains("error")) {
            const QString code = data["code"].toString();
            auto *card = new Card;
            const auto kind = code == "UNSUPPORTED" ? StateView::Kind::Unsupported : code == "PERMISSION" ? StateView::Kind::Permission : StateView::Kind::Error;
            auto *state = new StateView(kind, code == "UNSUPPORTED" ? QStringLiteral("이 기기에서 지원하지 않습니다") : QStringLiteral("설정을 읽지 못했습니다"),
                                        data["error"].toString(), true);
            if (kind == StateView::Kind::Error) connect(state->addAction(QStringLiteral("다시 시도")), &QPushButton::clicked, this, [this, id] { refresh(id); });
            card->body()->addWidget(state);
            area->box->addWidget(card);
            return;
        }
        if (id == "display") {
            // Resolution and refresh rate: one xrandr call, kept only after "유지" within 15 s.
            for (const auto &value : data["outputs"].toArray()) {
                const auto out = value.toObject();
                const auto now = out["current"].toObject();
                if (now.isEmpty()) continue;
                const QString name = out["name"].toString();
                auto *card = new Card(QStringLiteral("해상도 · 주사율"), name);
                QList<QPair<int, int>> sizes;
                QString preferred;
                for (const auto &m : out["modes"].toArray()) {
                    const auto o = m.toObject();
                    const QPair<int, int> size{o["w"].toInt(), o["h"].toInt()};
                    if (!sizes.contains(size)) sizes << size;
                    if (o["preferred"].toBool()) preferred = QStringLiteral("%1x%2").arg(size.first).arg(size.second);
                }
                auto *resolution = new Dropdown;
                for (const auto &size : sizes) {
                    const QString key = QStringLiteral("%1x%2").arg(size.first).arg(size.second);
                    resolution->addItem(QStringLiteral("%1 × %2%3").arg(size.first).arg(size.second)
                                        .arg(key == preferred ? QStringLiteral("  (권장 · 원래 해상도)") : QString()), key);
                }
                resolution->setCurrentIndex(resolution->findData(QStringLiteral("%1x%2").arg(now["w"].toInt()).arg(now["h"].toInt())));
                auto *rate = new Dropdown;
                const auto modes = out["modes"].toArray();
                auto fillRates = [rate, modes, now](const QString &key) {
                    rate->clear();
                    for (const auto &m : modes) {
                        const auto o = m.toObject();
                        if (QStringLiteral("%1x%2").arg(o["w"].toInt()).arg(o["h"].toInt()) != key) continue;
                        const double hz = o["hz"].toDouble();
                        if (rate->findData(hz) >= 0) continue;
                        rate->addItem(QStringLiteral("%1 Hz").arg(hz, 0, 'f', hz == qRound(hz) ? 0 : 2), hz);
                    }
                    int keep = -1;
                    for (int i = 0; i < rate->count(); ++i)
                        if (std::abs(rate->itemData(i).toDouble() - now["hz"].toDouble()) < .01) keep = i;
                    rate->setCurrentIndex(keep < 0 ? 0 : keep);
                };
                fillRates(resolution->currentData().toString());
                connect(resolution, qOverload<int>(&QComboBox::activated), rate, [resolution, fillRates] { fillRates(resolution->currentData().toString()); });
                card->addRow(new SettingRow(QStringLiteral("해상도"), QStringLiteral("원래 해상도가 가장 선명합니다. 크기는 아래 배율로 맞추세요."), resolution));
                card->addRow(new SettingRow(QStringLiteral("주사율"), QStringLiteral("높을수록 부드럽고, 낮을수록 배터리를 조금 아낍니다."), rate));
                auto *apply = new Button(QStringLiteral("적용"), Button::Variant::Primary);
                auto *bar = new InfoBar(Tone::Accent, {});
                bar->hide();
                auto *applyRow = new QHBoxLayout;
                applyRow->addStretch(1);
                applyRow->addWidget(apply);
                card->body()->addLayout(applyRow);
                card->body()->addWidget(bar);
                auto *countdown = new QTimer(card);
                auto *keep = bar->addAction(QStringLiteral("유지"));
                auto *undo = bar->addAction(QStringLiteral("되돌리기"));
                auto remaining = std::make_shared<int>(15);
                auto finish = [this, id, countdown, bar, apply](const QString &action) {
                    countdown->stop();
                    asyncCommand(backendPrograms.value(id), {action}, [this, id, action](bool ok, QString output) {
                        if (!ok) showMessage(Tone::Danger, QStringLiteral("화면 설정을 마무리하지 못했습니다"), output.left(300).trimmed());
                        else showMessage(action == "confirm" ? Tone::Success : Tone::Accent,
                                         action == "confirm" ? QStringLiteral("화면 설정을 유지합니다") : QStringLiteral("이전 화면 설정으로 돌아갔습니다"),
                                         action == "confirm" ? QStringLiteral("다시 로그인해도 이 설정이 적용됩니다.") : QString());
                        refresh(id);
                    });
                    bar->hide();
                    apply->setEnabled(true);
                };
                connect(keep, &QPushButton::clicked, card, [finish] { finish(QStringLiteral("confirm")); });
                connect(undo, &QPushButton::clicked, card, [finish] { finish(QStringLiteral("revert")); });
                connect(countdown, &QTimer::timeout, card, [=, this] {
                    if (--*remaining <= 0) { countdown->stop(); bar->hide(); apply->setEnabled(true); refresh(id); return; }
                    bar->setMessage(Tone::Accent, QStringLiteral("이 설정을 유지할까요? %1초 뒤 자동으로 되돌립니다").arg(*remaining),
                                    QStringLiteral("화면이 잠깐 깜빡일 수 있습니다."));
                });
                connect(apply, &QPushButton::clicked, card, [=, this] {
                    const QString mode = QStringLiteral("%1@%2").arg(resolution->currentData().toString()).arg(rate->currentData().toDouble());
                    apply->setEnabled(false);
                    asyncCommand(backendPrograms.value(id), {"set", name, mode}, [=, this](bool ok, QString output) {
                        const auto reply = QJsonDocument::fromJson(output.toUtf8()).object();
                        if (!ok || !reply["pending"].toBool()) {
                            apply->setEnabled(true);
                            showMessage(Tone::Danger, QStringLiteral("화면 설정을 바꾸지 못했습니다 — 바꾸지 않았습니다"),
                                        reply["error"].toString(output.left(300).trimmed()));
                            return;
                        }
                        *remaining = 15;
                        bar->setMessage(Tone::Accent, QStringLiteral("이 설정을 유지할까요? 15초 뒤 자동으로 되돌립니다"),
                                        QStringLiteral("화면이 잠깐 깜빡일 수 있습니다."));
                        bar->show();
                        countdown->start(1000);
                    });
                });
                area->box->addWidget(card);
            }
            const auto b = data["brightness"].toObject();
            auto *card = new Card(QStringLiteral("밝기"), b["device"].toString());
            if (b.isEmpty()) card->body()->addWidget(new StateView(StateView::Kind::Unsupported, QStringLiteral("밝기를 조절할 수 있는 화면이 없습니다"),
                                                                   QStringLiteral("외장 모니터는 모니터의 단추로 조절하세요."), true));
            else {
                auto *slider = liveSlider(1, 100, b["percent"].toInt(), [this, id](int v) {
                    backendSet(id, {"brightness", QString::number(v)}, QStringLiteral("밝기를 %1%로 바꿨습니다").arg(v)); });
                slider->setEnabled(b["writable"].toBool());
                auto *row = new SettingRow(QStringLiteral("화면 밝기"), b["writable"].toBool() ? QString() : QStringLiteral("이 장치의 밝기는 바꿀 수 없습니다"),
                                           withValue(slider, QStringLiteral("%1%").arg(b["percent"].toInt())));
                card->addRow(row);
            }
            area->box->addWidget(card);
        } else if (id == "audio") {
            for (const auto &group : {QPair<QString, QString>{"outputs", "출력"}, QPair<QString, QString>{"inputs", "입력"}}) {
                const auto devices = data[group.first].toArray();
                auto *card = new Card(group.second);
                if (devices.isEmpty()) card->body()->addWidget(new StateView(StateView::Kind::Empty, QStringLiteral("장치가 없습니다"), {}, true));
                for (const auto &value : devices) {
                    const auto d = value.toObject();
                    const QString device = QString::number(d["id"].toInt());
                    auto *controls = new QWidget;
                    auto *row = new QHBoxLayout(controls);
                    row->setContentsMargins(0, 0, 0, 0);
                    row->setSpacing(12);
                    row->addWidget(withValue(liveSlider(0, 100, d["volume"].toInt(), [this, id, device](int v) {
                        backendSet(id, {"set-volume", device, QString::number(v)}, QStringLiteral("음량을 %1%로 바꿨습니다").arg(v)); }),
                        QStringLiteral("%1%").arg(d["volume"].toInt())));
                    auto *mute = liveSwitch(!d["muted"].toBool(), [this, id, device](bool on) {
                        backendSet(id, {"mute", device, on ? QStringLiteral("off") : QStringLiteral("on")}, on ? QStringLiteral("소리를 켰습니다") : QStringLiteral("소리를 껐습니다")); });
                    mute->setAccessibleName(QStringLiteral("소리 켜기"));
                    row->addWidget(mute);
                    auto *line = new SettingRow(d["name"].toString(), d["default"].toBool() ? QStringLiteral("기본 장치") : QString(), controls);
                    card->addRow(line);
                }
                area->box->addWidget(card);
            }
        } else if (id == "input") {
            auto *card = new Card(QStringLiteral("포인터 · 키보드"));
            const auto pointer = data["pointer"].toObject(), keyboard = data["keyboard"].toObject(), pad = data["touchpad"].toObject();
            card->addRow(new SettingRow(QStringLiteral("포인터 속도"), {}, withValue(liveSlider(-100, 100, qRound(pointer["speed"].toDouble() * 100), [this, id](int v) {
                backendSet(id, {"set", QStringLiteral("pointer.speed=%1").arg(v / 100.0)}, QStringLiteral("포인터 속도를 바꿨습니다")); }), QString::number(qRound(pointer["speed"].toDouble() * 100)))));
            card->addRow(new SettingRow(QStringLiteral("왼손 사용"), QStringLiteral("주 단추와 보조 단추를 바꿉니다"), liveSwitch(pointer["left_handed"].toBool(), [this, id](bool on) {
                backendSet(id, {"set", QStringLiteral("pointer.left_handed=%1").arg(on ? "true" : "false")}, QStringLiteral("단추 방향을 바꿨습니다")); })));
            card->addRow(new SettingRow(QStringLiteral("키 반복 지연"), QStringLiteral("ms"), withValue(liveSlider(150, 1000, keyboard["delay"].toInt(600), [this, id](int v) {
                backendSet(id, {"set", QStringLiteral("keyboard.delay=%1").arg(v)}, QStringLiteral("키 반복 지연을 바꿨습니다")); }), QString::number(keyboard["delay"].toInt(600)))));
            area->box->addWidget(card);
            const auto prefs = data["keyboard_preferences"].toObject();
            if (!prefs.isEmpty()) {
                auto *keys = new Card(QStringLiteral("한/영 전환 및 기능키"));
                const bool apple = prefs["apple"].toBool();
                if (apple) {
                    auto modes = QList<QPair<QString, QString>>{{"2", QStringLiteral("F1~F12 우선")},
                        {"1", QStringLiteral("밝기·음량 우선")}, {"3", QStringLiteral("자동")}};
                    const QString mode = prefs["fnmode"].toString();
                    const QString saved = prefs["saved_fnmode"].toString();
                    const QString description = saved == mode
                        ? QStringLiteral("저장된 설정 · 다시 시작 후 유지")
                        : QStringLiteral("현재 값은 임시 · 선택하면 시스템에 저장합니다");
                    keys->addRow(new SettingRow(QStringLiteral("맥북 기능키"), description,
                        choice(modes, mode, [this, id](QString v) {
                            backendSet(id, {"set", QStringLiteral("keyboard.fnmode=") + v}, QStringLiteral("기능키 모드를 저장했습니다"));
                        })));
                }
                QList<QPair<QString, QString>> choices{{"right-alt", QStringLiteral("오른쪽 Alt (기본)")}};
                if (prefs["right_command_available"].toBool())
                    choices.append(qMakePair(QStringLiteral("right-command"), QStringLiteral("오른쪽 Command 추가 (즉시)")));
                choices.append(qMakePair(QStringLiteral("custom"), QStringLiteral("사용자 지정")));
                const QString selectedKey = prefs["switch_key"].toString("right-alt");
                const QString keyDescription = prefs["right_command_mapped"].toBool() && selectedKey != "right-command"
                    ? QStringLiteral("Command의 임시 매핑 감지 · 선택하면 다음 로그인에도 적용")
                    : QStringLiteral("기존 Alt 한/영과 왼쪽 Command 유지 · 오른쪽 Command만 직접 매핑");
                keys->addRow(new SettingRow(QStringLiteral("한/영 전환키"), keyDescription,
                    choice(choices, selectedKey, [this, id](QString v) {
                        backendSet(id, {"set", QStringLiteral("keyboard.switch_key=") + v}, QStringLiteral("한/영 전환 설정을 저장했습니다"));
                    })));
                keys->addRow(toolRow(QStringLiteral("입력기 고급 설정"), QStringLiteral("사용자 지정 전환키와 입력기 설정"), "fcitx5-configtool"));
                area->box->addWidget(keys);
            }
            auto *touch = new Card(QStringLiteral("터치패드"));
            if (!pad["present"].toBool())
                touch->body()->addWidget(new StateView(StateView::Kind::Unsupported, QStringLiteral("터치패드가 없습니다"), QStringLiteral("노트북이 아니거나 드라이버가 인식하지 못했습니다."), true));
            else {
                touch->addRow(new SettingRow(QStringLiteral("탭으로 클릭"), {}, liveSwitch(pad["tap"].toBool(), [this, id](bool on) {
                    backendSet(id, {"set", QStringLiteral("touchpad.tap=%1").arg(on ? "true" : "false")}, QStringLiteral("탭으로 클릭을 바꿨습니다")); })));
                touch->addRow(new SettingRow(QStringLiteral("자연스러운 스크롤"), QStringLiteral("손가락 방향으로 내용이 움직입니다"), liveSwitch(pad["natural_scroll"].toBool(), [this, id](bool on) {
                    backendSet(id, {"set", QStringLiteral("touchpad.natural_scroll=%1").arg(on ? "true" : "false")}, QStringLiteral("스크롤 방향을 바꿨습니다")); })));
            }
            area->box->addWidget(touch);
        } else if (id == "appearance") {
            auto *card = new Card(QStringLiteral("작업 표시줄"), QStringLiteral("바꾸면 작업 표시줄만 다시 그립니다"));
            auto setKey = [this, id](const QString &key) { return [this, id, key](QString v) { backendSet(id, {"set", key + QLatin1Char('=') + v}, QStringLiteral("작업 표시줄을 바꿨습니다")); }; };
            card->addRow(new SettingRow(QStringLiteral("위치"), {}, choice({{"bottom", "아래"}, {"top", "위"}, {"left", "왼쪽"}, {"right", "오른쪽"}}, data["position"].toString("bottom"), setKey("position"))));
            card->addRow(new SettingRow(QStringLiteral("크기"), QStringLiteral("작업 표시줄 높이"), choice({{"small", "작게 (40px)"}, {"medium", "보통 (48px)"}, {"large", "크게 (56px)"}}, data["size"].toString("medium"), setKey("size"))));
            card->addRow(new SettingRow(QStringLiteral("앱 아이콘"), {}, choice({{"24", "24px"}, {"28", "28px"}, {"32", "32px"}}, QString::number(data["icon_size"].toInt(28)), setKey("icon_size"))));
            card->addRow(new SettingRow(QStringLiteral("아이콘 간격"), {}, choice({{"compact", "좁게"}, {"normal", "보통"}, {"wide", "넓게"}}, data["spacing"].toString("normal"), setKey("spacing"))));
            card->addRow(new SettingRow(QStringLiteral("자동 숨김"), QStringLiteral("창이 작업 표시줄에 닿으면 숨깁니다"), liveSwitch(data["autohide"].toBool(), [this, id](bool on) {
                backendSet(id, {"set", QStringLiteral("autohide=%1").arg(on ? "true" : "false")}, on ? QStringLiteral("자동 숨김을 켰습니다") : QStringLiteral("자동 숨김을 껐습니다")); })));
            card->addRow(new SettingRow(QStringLiteral("고정 앱"), QStringLiteral("%1개 · 아이콘을 오른쪽 클릭해 고정 해제").arg(data["pinned"].toArray().size()), new QWidget));
            area->box->addWidget(card);
        } else if (id == "updates") {
            const auto k = data["kokage"].toObject();
            const QString state = k["state"].toString("idle");
            auto *card = new Card(QStringLiteral("Kokage 업데이트"), k["channel"].toString().isEmpty() ? QString() : QStringLiteral("채널: %1").arg(k["channel"].toString()));
            auto *tiles = new QHBoxLayout;
            tiles->setSpacing(12);
            const QString installed = k["installed"].toString(installedRelease());
            const QString latest = k["latest"].toString();
            auto *now = new StatTile(QStringLiteral("설치된 버전"));
            now->setValue(installed, {}, {});
            auto *newest = new StatTile(QStringLiteral("최신 버전"));
            const bool newer = !latest.isEmpty() && latest != installed;
            newest->setValue(latest.isEmpty() ? QStringLiteral("—") : latest, {},
                             k["checked_at"].isNull() ? QStringLiteral("아직 확인하지 않음")
                                                      : QStringLiteral("확인: %1").arg(QDateTime::fromSecsSinceEpoch(k["checked_at"].toInteger()).toString(QStringLiteral("M월 d일 HH:mm"))),
                             newer ? Tone::Accent : Tone::Success);
            tiles->addWidget(now);
            tiles->addWidget(newest);
            card->body()->addLayout(tiles);
            const bool busy = state == "checking" || state == "downloading" || state == "installing";
            if (busy) {
                const auto progress = k["progress"].toObject();
                auto *bar = new ProgressBar;
                bar->setRange(0, 100);
                bar->setValue(progress["percent"].toInt());
                const QString phase = state == "checking" ? QStringLiteral("확인하는 중") : state == "downloading" ? QStringLiteral("내려받는 중") : QStringLiteral("설치하는 중");
                card->addRow(new SettingRow(QStringLiteral("%1 · %2%").arg(phase).arg(progress["percent"].toInt()),
                                            QStringLiteral("이 창을 닫아도 계속됩니다. 설치 중에는 전원을 끄지 마세요."), bar));
                QTimer::singleShot(1500, this, [this] { if (pages->currentIndex() == ids.indexOf("updates")) refreshBackend("updates"); });
            }
            if (state == "failed")
                card->body()->addWidget(new InfoBar(Tone::Danger, QStringLiteral("업데이트 결과를 확인하세요"), k["error"].toString()));
            if (k["reboot_required"].toBool()) {
                auto *info = new InfoBar(Tone::Warning, QStringLiteral("다시 시작하면 업데이트가 적용됩니다"), QStringLiteral("열린 문서를 저장한 뒤 다시 시작하세요."));
                connect(info->addAction(QStringLiteral("다시 시작")), &QPushButton::clicked, this, [this] {
                    if (guard(QStringLiteral("kokage-update reboot")) && ask(this, DialogKind::Confirm, QStringLiteral("지금 다시 시작할까요?"), QStringLiteral("저장하지 않은 문서는 닫히기 전에 각 앱이 물어봅니다."), QStringLiteral("다시 시작")))
                        backendSet("updates", {"reboot"}, QStringLiteral("다시 시작합니다"));
                });
                card->body()->addWidget(info);
            }
            auto *actions = new QHBoxLayout;
            auto *check = new Button(QStringLiteral("업데이트 확인"), Variant::Secondary, QStringLiteral("refresh"));
            check->setEnabled(!busy);
            connect(check, &QPushButton::clicked, this, [this] { backendSet("updates", {"check"}, QStringLiteral("업데이트를 확인했습니다")); });
            actions->addWidget(check);
            if (newer && !k["reboot_required"].toBool()) {
                auto *install = new Button(QStringLiteral("%1 설치").arg(latest), Variant::Primary, QStringLiteral("download"));
                install->setEnabled(!busy);
                connect(install, &QPushButton::clicked, this, [this] { backendSet("updates", {"install"}, QStringLiteral("업데이트를 시작했습니다")); });
                actions->addWidget(install);
            }
            actions->addStretch();
            card->body()->addLayout(actions);
            area->box->addWidget(card);
            const auto changes = k["changelog"].toArray();
            if (!changes.isEmpty()) {
                auto *log = new Card(QStringLiteral("변경 내역"));
                for (const auto &value : changes) {
                    const auto entry = value.toObject();
                    QStringList items;
                    for (const auto &item : entry["items"].toArray()) items << QStringLiteral("· ") + item.toString();
                    auto *row = new SettingRow(QStringLiteral("%1  %2").arg(entry["version"].toString(), entry["date"].toString()), items.join(QLatin1Char('\n')), new QWidget);
                    log->addRow(row);
                }
                area->box->addWidget(log);
            }
            auto *history = new Card(QStringLiteral("업데이트 기록 · 되돌리기"));
            const auto past = k["history"].toArray();
            if (past.isEmpty()) history->body()->addWidget(note(QStringLiteral("아직 기록이 없습니다."), Tokens::body));
            for (const auto &value : past) {
                const auto entry = value.toObject();
                const QString result = entry["result"].toString();
                auto *tag = new Tag(result == "success" ? QStringLiteral("완료") : result == "rolled-back" ? QStringLiteral("되돌림") : QStringLiteral("실패"),
                                    result == "success" ? Tone::Success : result == "rolled-back" ? Tone::Neutral : Tone::Danger);
                history->addRow(new SettingRow(entry["version"].toString(), entry["date"].toString(), tag));
            }
            const auto rollback = k["rollback"].toObject();
            if (rollback["available"].toBool()) {
                auto *button = new Button(QStringLiteral("%1(으)로 되돌리기").arg(rollback["version"].toString()), Variant::Danger, {});
                button->setEnabled(!busy);
                connect(button, &QPushButton::clicked, this, [this, rollback] {
                    if (guard(QStringLiteral("kokage-update rollback")) && ask(this, DialogKind::Destructive, QStringLiteral("%1(으)로 되돌릴까요?").arg(rollback["version"].toString()),
                            QStringLiteral("이후 설치한 Kokage 업데이트가 취소됩니다. 사용자 파일은 그대로 둡니다. 다시 시작해야 끝납니다."), QStringLiteral("되돌리기")))
                        backendSet("updates", {"rollback"}, QStringLiteral("되돌리기를 준비했습니다 — 다시 시작하면 적용됩니다"));
                });
                history->addRow(new SettingRow(QStringLiteral("이전 버전으로 되돌리기"), QStringLiteral("되돌릴 수 있는 버전: %1").arg(rollback["version"].toString()), button));
            } else {
                history->addRow(new SettingRow(QStringLiteral("이전 버전으로 되돌리기"), rollback["reason"].toString(QStringLiteral("되돌릴 수 있는 이전 버전이 없습니다")), new QWidget));
            }
            area->box->addWidget(history);
        } else if (id == "power") {
            auto *card = new Card(QStringLiteral("절전 · 잠금"));
            const QList<QPair<QString, QString>> minutes{{"60", "1분"}, {"120", "2분"}, {"300", "5분"}, {"600", "10분"}, {"900", "15분"}, {"1800", "30분"}, {"0", "안 함"}};
            const QList<QPair<QString, QString>> sleeps{{"300", "5분"}, {"600", "10분"}, {"900", "15분"}, {"1800", "30분"}, {"3600", "1시간"}, {"0", "안 함"}};
            auto setKey = [this, id](const QString &key) { return [this, id, key](QString v) { backendSet(id, {"set", key + QLatin1Char('=') + v}, QStringLiteral("전원 설정을 바꿨습니다")); }; };
            card->addRow(new SettingRow(QStringLiteral("화면 끄기"), QStringLiteral("입력이 없을 때"), choice(minutes, QString::number(data["idle_off_s"].toInt()), setKey("idle_off_s"))));
            card->addRow(new SettingRow(QStringLiteral("절전"), QStringLiteral("입력이 없을 때"), choice(sleeps, QString::number(data["idle_suspend_s"].toInt()), setKey("idle_suspend_s"))));
            card->addRow(new SettingRow(QStringLiteral("덮개를 닫으면"), {}, choice({{"suspend", "절전"}, {"lock", "잠금만"}, {"nothing", "아무것도 안 함"}}, data["lid"].toString(), setKey("lid"))));
            card->addRow(new SettingRow(QStringLiteral("전원 단추를 누르면"), {}, choice({{"ask", "물어보기"}, {"suspend", "절전"}, {"poweroff", "끄기"}}, data["power_button"].toString(), setKey("power_button"))));
            area->box->addWidget(card);
        } else if (id == "battery") {
            renderBatteryCare(area, data);
        } else if (id == "wifi") {
            renderWifi(area, data);
        }
    }
    // Battery charge protection (kokage-battery): only what the firmware offers.
    void renderBatteryCare(Area *area, const QJsonObject &data) {
        auto *card = new Card(QStringLiteral("배터리 보호"), QStringLiteral("충전 한도"));
        if (!data["supported"].toBool()) {
            card->body()->addWidget(new StateView(StateView::Kind::Unsupported, QStringLiteral("이 기기에서는 충전 한도를 바꿀 수 없습니다"),
                                                  data["note"].toString(), true));
            area->box->addWidget(card);
            return;
        }
        card->addRow(new SettingRow(QStringLiteral("배터리 보호"), QStringLiteral("늘 전원에 꽂아 쓰는 노트북의 배터리 수명을 늘립니다"),
                                    liveSwitch(data["protect"].toBool(), [this](bool on) {
                                        backendSet("battery", {"set", on ? QStringLiteral("protect=on") : QStringLiteral("protect=off")},
                                                   on ? QStringLiteral("배터리 보호를 켰습니다") : QStringLiteral("배터리 보호를 껐습니다")); })));
        if (data["method"].toString() == "threshold") {
            QList<QPair<QString, QString>> limits;
            for (const auto &value : data["limits"].toArray()) limits.append({QString::number(value.toInt()), QStringLiteral("%1%").arg(value.toInt())});
            card->addRow(new SettingRow(QStringLiteral("충전 멈춤"), QStringLiteral("이 충전량에 닿으면 충전을 멈춥니다"),
                                        choice(limits, QString::number(data["limit"].toInt(100)), [this](QString v) {
                                            backendSet("battery", {"set", QStringLiteral("limit=") + v}, QStringLiteral("충전 한도를 바꿨습니다")); })));
        }
        card->body()->addWidget(note(data["note"].toString()));
        area->box->addWidget(card);
    }
    // Wi-Fi list (kokage-network). The password goes to the backend through standard input only.
    void renderWifi(Area *area, const QJsonObject &data) {
        const auto wifi = data["wifi"].toObject();
        auto *card = new Card(QStringLiteral("Wi-Fi"));
        if (wifi["hardware_blocked"].toBool()) {
            card->body()->addWidget(new StateView(StateView::Kind::Unsupported, QStringLiteral("무선 스위치가 꺼져 있습니다"),
                                                  QStringLiteral("비행기 모드 키(Fn)나 기기의 무선 스위치를 확인하세요."), true));
            area->box->addWidget(card);
            return;
        }
        const bool enabled = wifi["enabled"].toBool();
        card->addRow(new SettingRow(QStringLiteral("Wi-Fi 사용"), {}, liveSwitch(enabled, [this](bool on) {
            backendSet("wifi", {"radio", on ? QStringLiteral("on") : QStringLiteral("off")}, on ? QStringLiteral("Wi-Fi를 켰습니다") : QStringLiteral("Wi-Fi를 껐습니다")); })));
        if (enabled) {
            const auto networks = wifi["networks"].toArray();
            if (networks.isEmpty()) card->body()->addWidget(note(QStringLiteral("주변에서 찾은 네트워크가 없습니다. '다시 검색'을 눌러 보세요.")));
            int shown = 0;
            for (const auto &value : networks) {
                if (++shown > 12) break;
                const auto net = value.toObject();
                const QString ssid = net["ssid"].toString();
                const bool active = net["active"].toBool(), secure = net["secure"].toBool(), saved = net["saved"].toBool();
                QStringList facts{QStringLiteral("신호 %1%").arg(net["signal"].toInt()), secure ? QStringLiteral("암호") : QStringLiteral("열린 네트워크")};
                if (active) facts.prepend(QStringLiteral("연결됨"));
                else if (saved) facts << QStringLiteral("저장됨");
                auto *buttons = new QWidget;
                auto *row = new QHBoxLayout(buttons);
                row->setContentsMargins(0, 0, 0, 0);
                row->setSpacing(8);
                if (saved && !active) {
                    auto *forget = new Button(QStringLiteral("삭제"), Variant::Subtle, {});
                    connect(forget, &QPushButton::clicked, this, [this, ssid] {
                        if (guard(QStringLiteral("kokage-network forget")) &&
                            ask(this, DialogKind::Destructive, QStringLiteral("'%1'을(를) 지울까요?").arg(ssid),
                                QStringLiteral("저장된 암호도 함께 지웁니다."), QStringLiteral("삭제")))
                            backendSet("wifi", {"forget", ssid}, QStringLiteral("저장된 네트워크를 지웠습니다"));
                    });
                    row->addWidget(forget);
                }
                auto *action = new Button(active ? QStringLiteral("연결 끊기") : QStringLiteral("연결"), active ? Variant::Secondary : Variant::Primary, {});
                connect(action, &QPushButton::clicked, this, [this, ssid, active, secure, saved] {
                    if (active) backendSet("wifi", {"disconnect"}, QStringLiteral("연결을 끊었습니다"));
                    else if (!secure || saved) backendSet("wifi", {"connect", ssid}, QStringLiteral("'%1'에 연결했습니다").arg(ssid));
                    else connectWithPassword(ssid);
                });
                row->addWidget(action);
                card->addRow(new SettingRow(ssid, facts.join(QStringLiteral(" · ")), buttons));
            }
            auto *head = new QHBoxLayout;
            auto *rescan = new Button(QStringLiteral("다시 검색"), Variant::Secondary, QStringLiteral("refresh"));
            connect(rescan, &QPushButton::clicked, this, [this] { backendSet("wifi", {"scan"}, QStringLiteral("주변 네트워크를 다시 찾았습니다")); });
            head->addWidget(rescan);
            head->addStretch();
            card->body()->addLayout(head);
        }
        area->box->addWidget(card);
    }
    void connectWithPassword(const QString &ssid) {
        if (!guard(QStringLiteral("kokage-network connect"))) return;
        bool accepted = false;
        const QString password = QInputDialog::getText(this, QStringLiteral("'%1'에 연결").arg(ssid), QStringLiteral("Wi-Fi 암호"),
                                                       QLineEdit::Password, {}, &accepted);
        if (!accepted || password.isEmpty()) return;
        showMessage(Tone::Neutral, QStringLiteral("'%1'에 연결하는 중…").arg(ssid));
        asyncCommand(backendPrograms.value("wifi"), {"connect", ssid, "--password-stdin"}, [this, ssid](bool ok, QString output) {
            const auto data = QJsonDocument::fromJson(output.toUtf8()).object();
            if (ok) showMessage(Tone::Success, QStringLiteral("'%1'에 연결했습니다").arg(ssid));
            else showMessage(Tone::Danger, QStringLiteral("연결하지 못했습니다"), data["error"].toString(QStringLiteral("암호를 확인하세요.")));
            refresh("wifi");
        }, password.toUtf8() + '\n');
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
        addBackendArea("battery", page->content());
        addBackendArea("power", page->content());
        QFile model("/sys/class/dmi/id/product_name");
        QFile vendor("/sys/class/dmi/id/sys_vendor");
        if (!sandbox && model.open(QIODevice::ReadOnly) && vendor.open(QIODevice::ReadOnly) &&
            model.readAll().trimmed() == "MacBookPro12,1" && vendor.readAll().trimmed() == "Apple Inc.") {
            auto *fan = new Card(QStringLiteral("MacBook 팬 제어"));
            auto *status = new QLabel(QStringLiteral("온도와 팬 회전수를 읽는 중…"));
            status->setWordWrap(true);
            status->setTextFormat(Qt::PlainText);
            fan->body()->addWidget(status);
            fan->body()->addWidget(note(QStringLiteral("Apple 자동 제어를 유지합니다. 보조 모드는 CPU 온도에 따라 최소 회전수만 올립니다. 다른 팬 제어 앱과 함께 사용하지 마세요.")));
            auto *line = new QHBoxLayout;
            auto *mode = new QComboBox;
            mode->setAccessibleName(QStringLiteral("팬 모드"));
            mode->addItem(QStringLiteral("Apple 자동 · 보조 끄기"), "auto");
            mode->addItem(QStringLiteral("저소음"), "quiet");
            mode->addItem(QStringLiteral("균형"), "balanced");
            mode->addItem(QStringLiteral("저발열"), "cool");
            mode->setCurrentIndex(-1);
            mode->setPlaceholderText(QStringLiteral("팬 모드 선택"));
            auto *apply = new Button(QStringLiteral("적용"), Variant::Primary, QStringLiteral("check"));
            apply->setEnabled(false);
            auto *poll = new Button(QStringLiteral("새로 고침"), Variant::Secondary, QStringLiteral("refresh"));
            line->addWidget(mode, 1);
            line->addWidget(apply);
            line->addWidget(poll);
            fan->body()->addLayout(line);
            page->content()->addWidget(fan);
            auto readFan = [this, poll, status] {
                if (!poll->isEnabled()) return;
                poll->setEnabled(false);
                asyncCommand("/usr/sbin/kokage-fan", {"status"}, [poll, status](bool ok, QString out) {
                    status->setText(ok ? out.trimmed() : QStringLiteral("센서를 읽을 수 없습니다. %1").arg(out.trimmed()));
                    poll->setEnabled(true);
                });
            };
            connect(poll, &QPushButton::clicked, this, readFan);
            connect(mode, &QComboBox::currentIndexChanged, this, [apply](int i) { apply->setEnabled(i >= 0); });
            connect(apply, &QPushButton::clicked, this, [this, mode, apply, readFan] {
                mode->setEnabled(false);
                apply->setEnabled(false);
                asyncCommand("/usr/bin/pkexec", {"/usr/sbin/kokage-fan", mode->currentData().toString()},
                             [this, mode, apply, readFan](bool ok, QString out) {
                    mode->setEnabled(true);
                    apply->setEnabled(true);
                    showMessage(ok ? Tone::Success : Tone::Danger,
                                ok ? QStringLiteral("팬 설정을 적용했습니다") : QStringLiteral("팬 설정을 적용하지 못했습니다"),
                                out.trimmed().left(300));
                    readFan();
                });
            });
            auto *timer = new QTimer(fan);
            connect(timer, &QTimer::timeout, fan, [fan, readFan] { if (fan->isVisible()) readFan(); });
            timer->start(5000);
            readFan();
        }
        auto *sleep = new Card(backendAvailable("power") ? QStringLiteral("LXQt 전원 관리") : QStringLiteral("절전 · 잠금"));
        sleep->addRow(fallbackRow("power", QStringLiteral("자동 잠금 · 절전 · 덮개 닫기"), QStringLiteral("화면 끄기 · 절전까지의 시간 · 전원 단추 동작"),
                              "lxqt-config-powermanagement"));
        page->content()->addWidget(sleep);
        page->finish();
    }

    void buildNetwork() {
        auto *page = addPage("network", "wifi", "네트워크", "네트워크 · Bluetooth", {}, nullptr, true);
        addBackendArea("wifi", page->content());
        addArea("network", page->content());
        page->finish();
    }

    void updateCurrentTheme(const QString &family, const QString &variant) {
        for (auto *tile : std::as_const(familyTiles)) tile->setChecked(tile->family() == family);
        if (!currentTheme) return;
        QString name = family;
        for (const auto &entry : Tokens::themes) if (family == QLatin1String(entry.family)) name = QString::fromUtf8(entry.nameKo);
        currentTheme->setText(QStringLiteral("지금 테마: %1 · %2").arg(name, variant == QLatin1String("dark") ? QStringLiteral("다크") : QStringLiteral("라이트")));
    }
    void syncThemeControls() {
        const auto variant = azureVariant();
        modeChoice->setCurrentIndex(variant == QLatin1String("dark") ? 1 : 0);
        for (auto *tile : std::as_const(familyTiles)) tile->setMode(variant);
        updateCurrentTheme(azureFamily(), variant);
        syncWallpaperChoice();
    }

    void refreshAppearance() {
        applyAppearance(*this);
        if (modeChoice && wallpaperChoice && modeChoice->isEnabled()) syncThemeControls();
        update();
    }

    void applyTheme(const QString &family, const QString &variant, const QString &wall = {}, const QString &dock = {}, const QString &studio = {}) {
        if (!modeChoice || !modeChoice->isEnabled()) return;
        wallpaperChoice->setEnabled(false);
        resetTheme->setEnabled(false);
        dockAction->setEnabled(false);
        studioAction->setEnabled(false);
        for (auto *tile : std::as_const(familyTiles)) tile->setEnabled(false);
        if (modeChoice) modeChoice->setEnabled(false);
        showMessage(Tone::Accent, QStringLiteral("테마 적용 중…"));
        QStringList args{variant, "--theme", family};
        if (!studio.isEmpty()) args << "--studio" << studio;
        if (!dock.isEmpty()) args << "--dock" << dock;
        if (!wall.isEmpty()) args << "--wallpaper" << wall;
        asyncCommand("kokage-azure", args, [this, dock, studio](bool ok, QString output) {
            wallpaperChoice->setEnabled(true);
            resetTheme->setEnabled(true);
            dockAction->setEnabled(true);
            studioAction->setEnabled(true);
            for (auto *tile : std::as_const(familyTiles)) tile->setEnabled(true);
            modeChoice->setEnabled(true);
            syncThemeControls();
            if (ok) {
                if (!studio.isEmpty()) {
                    showMessage(Tone::Success, QStringLiteral("Studio를 적용했습니다"),
                                QStringLiteral("아이콘이 그대로인 앱은 다시 열거나 로그아웃 후 다시 로그인하세요."));
                } else {
                    showMessage(Tone::Success, dock.isEmpty() ? QStringLiteral("테마를 적용했습니다") : QStringLiteral("패널 설정을 저장했습니다. 다시 로그인하세요"), output.trimmed().left(200));
                }
            } else {
                showMessage(Tone::Danger, QStringLiteral("적용하지 못했습니다. 현재 설정을 확인하세요"), output.trimmed().left(300));
            }
        });
    }
    QString installedRelease() const {
        QFile file(QStringLiteral("/etc/kokage-release"));
        if (fixtures.isEmpty() && file.open(QIODevice::ReadOnly)) {
            const QString line = QString::fromUtf8(file.readLine()).trimmed();
            if (!line.isEmpty()) return line;
        }
        return fixtures.isEmpty() ? QStringLiteral("알 수 없음") : QStringLiteral("Kokage OS 1.0 (예시)");
    }
    void refreshBackend(const QString &id) {
        if (!backendAvailable(id)) return;
        collect(id, QStringLiteral("cmd:") + backendPrograms.value(id), [this, id](QJsonObject data) { renderBackend(id, data); });
    }
    QString azureVariant() const {
        QFile file(QDir::homePath() + QStringLiteral("/.config/kokage/azure.json"));
        if (file.open(QIODevice::ReadOnly)) {
            const auto variant = QJsonDocument::fromJson(file.readAll()).object()["variant"].toString();
            if (variant == "light" || variant == "dark") return variant;
        }
        return isDark(this) ? QStringLiteral("dark") : QStringLiteral("light");
    }
    QString azureFamily() const {
        QFile file(QDir::homePath() + QStringLiteral("/.config/kokage/azure.json"));
        if (file.open(QIODevice::ReadOnly)) {
            const auto family = QJsonDocument::fromJson(file.readAll()).object()["theme"].toString();
            for (const auto &theme : Tokens::themes) if (family == QLatin1String(theme.family)) return family;
        }
        if (const auto *theme = themeFor(palette())) return QString::fromLatin1(theme->family);
        return QStringLiteral("azure");
    }
    double azureScale() const {
        // No explicit choice yet: the session picked a scale from the panel's
        // physical DPI (56kokage-kwin), so show the effective one.
        QFile file(QDir::homePath() + QStringLiteral("/.config/kokage/azure.json"));
        if (QFile::exists(QDir::homePath() + QStringLiteral("/.config/kokage/xft-dpi")) && file.open(QIODevice::ReadOnly)) {
            const double scale = QJsonDocument::fromJson(file.readAll()).object()["scale"].toDouble(0);
            if (scale > 0) return scale;
        }
        auto *screen = QGuiApplication::primaryScreen();
        return screen ? qRound(screen->logicalDotsPerInch() / 96.0 * screen->devicePixelRatio() * 4) / 4.0 : 1;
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
        screenCard->body()->addWidget(note(screens.size() > 1 ? QStringLiteral("화면 %1개 · 해상도·주사율은 아래에서, 화면 위치·방향은 화면 배치 도구에서 바꿉니다.").arg(screens.size())
                                                                : QStringLiteral("해상도·주사율은 아래에서 바꿉니다.")));
        page->content()->addWidget(screenCard);

        auto *scaleCard = new Card(QStringLiteral("화면 배율"), QStringLiteral("모든 화면에 같은 배율 (X11) · 다시 로그인하면 적용"));
        const QList<double> scales{1, 1.25, 1.5, 1.75, 2};
        scaleChoice = new Segmented({QStringLiteral("100%"), QStringLiteral("125%"), QStringLiteral("150%"), QStringLiteral("175%"), QStringLiteral("200%")});
        scaleChoice->setMinimumWidth(380);
        scaleChoice->setMaximumWidth(500);
        const bool kwin = QFileInfo::exists(QStringLiteral("/usr/share/kokage/kwin-session")) || !fixtures.isEmpty();
        const double current = azureScale();
        const int currentIndex = scales.indexOf(current);
        scaleChoice->setCurrentIndex(currentIndex < 0 ? 0 : currentIndex);
        for (int i : {1, 2, 3}) scaleChoice->setItemEnabled(i, kwin);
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
        // One recommendation for this screen, from its pixel width (15-16" laptops).
        const int pixelWidth = primary ? qRound(primary->geometry().width() * primary->devicePixelRatio()) : 1920;
        auto *advice = text(pixelWidth >= 2560 ? QStringLiteral("이 화면은 175% (글자를 더 키우려면 200%)")
                          : pixelWidth >= 1920 ? QStringLiteral("이 화면은 150%") : QStringLiteral("이 화면은 100%"));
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
                    const int previous = QList<double>{1, 1.25, 1.5, 1.75, 2}.indexOf(azureScale());
                    scaleChoice->setCurrentIndex(previous < 0 ? 0 : previous);
                    updateWorkArea(azureScale());
                }
            });
        };
        page->content()->addWidget(scaleCard);

        addBackendArea("display", page->content());
        if (!backendAvailable("display")) {
            auto *brightness = new Card(QStringLiteral("밝기"));
            brightness->addRow(fallbackRow("display", QStringLiteral("화면 밝기"), QStringLiteral("LXQt 밝기 도구"), "lxqt-config-brightness"));
            page->content()->addWidget(brightness);
        }
        page->finish();
    }

    void buildSound() {
        auto *page = addPage("audio", "sound", "소리", "소리", QStringLiteral("출력 · 입력 장치"));
        addBackendArea("audio", page->content());
        auto *card = new Card(backendAvailable("audio") ? QStringLiteral("고급") : QStringLiteral("출력 · 입력"));
        card->addRow(fallbackRow("audio", QStringLiteral("출력 · 입력 · 마이크"), QStringLiteral("장치 선택 · 앱별 음량 · 입력 레벨"), "pavucontrol-qt"));
        page->content()->addWidget(card);
        page->finish();
    }

    void buildInput() {
        auto *page = addPage("input", "keyboard", "입력 장치", "키보드 · 마우스 · 터치패드", {});
        addBackendArea("input", page->content());
        auto *devices = new Card(backendAvailable("input") ? QStringLiteral("고급") : QStringLiteral("장치"));
        devices->addRow(fallbackRow("input", QStringLiteral("키보드 · 마우스 · 터치패드"), QStringLiteral("반복 속도 · 포인터 속도 · 탭으로 클릭"), "lxqt-config-input"));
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

    void syncWallpaperChoice() {
        QFile file(QDir::homePath() + QStringLiteral("/.config/kokage/azure.json"));
        QJsonObject state;
        if (file.open(QIODevice::ReadOnly)) state = QJsonDocument::fromJson(file.readAll()).object();
        if (dockAction)
            dockAction->setText(state["prior_panel"].isObject() ? QStringLiteral("분리 전 패널 복구") : QStringLiteral("하단 독 분리"));
        auto policy = state["wallpaper_policy"].toString(QStringLiteral("auto"));
        QSettings files(QDir::homePath() + QStringLiteral("/.config/pcmanfm-qt/lxqt/settings.conf"), QSettings::IniFormat);
        const auto path = files.value(QStringLiteral("Desktop/Wallpaper")).toString();
        if (!path.isEmpty() && path != state["wallpaper_applied"].toString()
            && (state.contains("wallpaper_applied") || !path.startsWith("/usr/share/backgrounds/kokage")))
            policy = QStringLiteral("keep");
        wallpaperChoice->setCurrentIndex(qMax(0, wallpaperChoice->findData(policy)));
    }
    void studioOptions() {
        if (changing || !modeChoice->isEnabled()) return;
        QDialog dialog(this);
        dialog.setWindowTitle(QStringLiteral("Kokage Studio"));
        applyAppearance(dialog);
        dialog.resize(514, 0);
        auto *box = new QVBoxLayout(&dialog);
        box->setContentsMargins(24,20,24,20);
        box->setSpacing(16);
        box->addWidget(note(QStringLiteral("Studio 꾸미기"), Tokens::title));
        auto *form = new QFormLayout;
        form->setSpacing(10);
        form->setFieldGrowthPolicy(QFormLayout::AllNonFixedFieldsGrow);
        auto *theme = new QComboBox;
        const auto currentFamily = azureFamily();
        QString currentName = currentFamily;
        for (const auto &entry : Tokens::themes)
            if (currentFamily == QLatin1String(entry.family)) currentName = QString::fromUtf8(entry.nameKo);
        theme->addItem(QStringLiteral("현재 유지 · %1").arg(currentName), currentFamily);
        theme->addItem(QStringLiteral("Shizuku"), QStringLiteral("shizuku"));
        theme->addItem(QStringLiteral("Lumen"), QStringLiteral("lumen"));
        auto *mode = new QComboBox;
        mode->addItem(QStringLiteral("라이트"), QStringLiteral("light"));
        mode->addItem(QStringLiteral("다크"), QStringLiteral("dark"));
        mode->setCurrentIndex(azureVariant() == "dark" ? 1 : 0);
        auto *style = new QComboBox;
        style->addItem(QStringLiteral("Ink · 추천"), QStringLiteral("ink"));
        style->addItem(QStringLiteral("기본 아이콘"), QStringLiteral("classic"));
        style->addItem(QStringLiteral("Line"), QStringLiteral("line"));
        style->addItem(QStringLiteral("Cut"), QStringLiteral("pearl"));
        QJsonObject state;
        QFile marker(QDir::homePath()+QStringLiteral("/.config/kokage/azure.json"));
        if (marker.open(QIODevice::ReadOnly)) state = QJsonDocument::fromJson(marker.readAll()).object();
        const auto activeStyle = state.value(QStringLiteral("studio")).toString(QStringLiteral("classic"));
        // The trial also wrote classic during ordinary theme changes. With no
        // explicit choice on record, recommend Ink without altering the profile.
        const auto saved = state.value(QStringLiteral("studio_choice")).toString(
            activeStyle == QLatin1String("classic") ? QString() : activeStyle);
        const int index = style->findData(saved);
        style->setCurrentIndex(index >= 0 ? index : style->findData(QStringLiteral("ink")));
        theme->setAccessibleName(QStringLiteral("테마"));
        mode->setAccessibleName(QStringLiteral("화면 모드"));
        style->setAccessibleName(QStringLiteral("아이콘"));
        form->addRow(QStringLiteral("테마"),theme);
        form->addRow(QStringLiteral("화면 모드"),mode);
        form->addRow(QStringLiteral("아이콘"),style);
        box->addLayout(form);
        auto *strip = new QFrame;
        strip->setObjectName(QStringLiteral("studioIconPreview"));
        auto *icons = new QHBoxLayout(strip);
        icons->setContentsMargins(12, 16, 12, 14);
        icons->setSpacing(8);
        const QStringList names{"system-file-manager", "web-browser", "utilities-terminal", "preferences-system", "accessories-text-editor"};
        const QStringList labels{QStringLiteral("파일"), QStringLiteral("브라우저"), QStringLiteral("터미널"),
                                 QStringLiteral("설정"), QStringLiteral("노트")};
        QList<QLabel *> glyphs;
        for (int i = 0; i < names.size(); ++i) {
            auto *column = new QVBoxLayout;
            column->setSpacing(7);
            auto *glyph = new QLabel;
            glyph->setFixedSize(40, 40);
            glyph->setAlignment(Qt::AlignCenter);
            glyph->setAccessibleName(labels[i]);
            column->addWidget(glyph, 0, Qt::AlignHCenter);
            auto *caption = new QLabel(labels[i]);
            setTextRole(*caption, Tokens::caption);
            caption->setAlignment(Qt::AlignCenter);
            column->addWidget(caption);
            glyphs.append(glyph);
            icons->addLayout(column, 1);
        }
        auto refresh = [=] {
            const auto variant = mode->currentData().toString();
            const auto family = theme->currentData().toString();
            const auto chosen = style->currentData().toString();
            const auto suffix = variant == QLatin1String("dark") ? QStringLiteral("Dark") : QStringLiteral("Light");
            QString title = family;
            title[0] = title[0].toUpper();
            const auto dir = chosen == QLatin1String("classic") ? title : QStringLiteral("Studio-") + chosen;
            for (const auto &entry : Tokens::themes) {
                if (family != QLatin1String(entry.family) || variant != QLatin1String(entry.variant)) continue;
                const auto &c = *entry.colors;
                strip->setStyleSheet(QStringLiteral("QFrame#studioIconPreview {background:%1;border:1px solid %2;border-radius:12px;} QLabel {color:%3;}")
                    .arg(QColor::fromRgba(c.window).name(), QColor::fromRgba(c.border).name(), QColor::fromRgba(c.text).name()));
                break;
            }
            for (int i = 0; i < names.size(); ++i) {
                const auto path = QStringLiteral("/usr/share/icons/Kokage-%1-%2/scalable/apps/%3.svg").arg(dir, suffix, names[i]);
                glyphs[i]->setPixmap(QIcon(path).pixmap(QSize(36, 36), glyphs[i]->devicePixelRatioF()));
            }
        };
        for (auto *select : {theme, mode, style})
            connect(select, qOverload<int>(&QComboBox::currentIndexChanged), &dialog, refresh);
        refresh();
        box->addWidget(strip);
        auto *match = new QCheckBox(QStringLiteral("배경화면도 테마에 맞추기"));
        box->addWidget(match);
        box->addWidget(note(QStringLiteral("고정 앱과 패널 배치는 현재 설정을 유지합니다."), Tokens::caption));
        auto *actions = new QHBoxLayout;
        auto *undo = new Button(QStringLiteral("직전 적용 취소"), Variant::Secondary, QStringLiteral("refresh"));
        auto *commit = new Button(QStringLiteral("한 번에 적용"), Variant::Primary, QStringLiteral("check"));
        actions->addWidget(undo);
        actions->addStretch();
        auto *cancel = new Button(QStringLiteral("닫기"), Variant::Secondary);
        actions->addWidget(cancel);
        actions->addWidget(commit);
        box->addLayout(actions);
        connect(commit,&QPushButton::clicked,&dialog,&QDialog::accept);
        connect(cancel,&QPushButton::clicked,&dialog,&QDialog::reject);
        connect(undo,&QPushButton::clicked,&dialog,[&dialog]{dialog.done(2);});
        const int result=dialog.exec();
        if (changing) return;
        if (result==2) {
            if (!ask(this,DialogKind::Confirm,QStringLiteral("Studio 적용을 취소할까요?"),
                     QStringLiteral("직전 설정을 복원합니다. 적용 후 다른 설정을 바꾸었다면 복원하지 않습니다."),QStringLiteral("복원"))) return;
            setEnabled(false);
            asyncCommand("kokage-azure",{"restore","--studio-only"},[this](bool ok, QString output) {
                setEnabled(true);
                if (ok) syncThemeControls();
                showMessage(ok?Tone::Success:Tone::Warning,ok?QStringLiteral("복원했습니다. 다시 로그인하세요"):QStringLiteral("이전 설정을 복원할 수 없습니다"),output.trimmed().right(180));
            });
        } else if (result==QDialog::Accepted) {
            const auto v=mode->currentData().toString();
            modeChoice->setCurrentIndex(mode->currentIndex());
            for (auto *tile : std::as_const(familyTiles)) tile->setMode(v);
            applyTheme(theme->currentData().toString(),v,match->isChecked() ? QStringLiteral("auto") : QStringLiteral("preserve"),{},style->currentData().toString());
        }
    }

    void buildAppearance() {
        auto *page = addPage("appearance", "palette", "개인화", "개인화", QStringLiteral("테마 · 밝기 · 작업 표시줄 · 글꼴"));
        const QString family = azureFamily();
        const QString variant = azureVariant();
        auto *theme = new Card(QStringLiteral("테마"), QStringLiteral("선택하면 바로 적용되며 이전 설정은 자동 저장됩니다"));
        modeChoice = new Segmented({QStringLiteral("라이트"), QStringLiteral("다크")});
        modeChoice->setCurrentIndex(variant == QLatin1String("dark") ? 1 : 0);
        theme->addTrailing(modeChoice);
        currentTheme = note({}, Tokens::body);
        theme->body()->addWidget(currentTheme);
        studioAction = new Button(QStringLiteral("Studio 꾸미기"), Variant::Primary, QStringLiteral("palette"));
        connect(studioAction,&QPushButton::clicked,this,[this]{studioOptions();});
        theme->body()->addWidget(studioAction,0,Qt::AlignLeft);
        auto *featured = new FlowRow(238);
        auto *grid = new FlowRow(212);
        QStringList seen{QStringLiteral("lumen"), QStringLiteral("shizuku")};
        for (const auto &entry : Tokens::themes) {
            const QString id = QString::fromLatin1(entry.family);
            if (seen.contains(id)) continue;
            seen << id;
        }
        for (const auto &id : std::as_const(seen)) {
            auto *tile = new FamilyTile(id);
            tile->setMode(variant);
            tile->setChecked(id == family);
            familyTiles.append(tile);
            if (id=="lumen" || id=="shizuku") featured->addWidget(tile);
            else grid->addWidget(tile);
            connect(tile, &QAbstractButton::clicked, this, [this, id] { applyTheme(id, modeChoice->currentIndex() == 1 ? "dark" : "light"); });
        }
        wallpaperChoice = new QComboBox;
        wallpaperChoice->setAccessibleName(QStringLiteral("배경화면"));
        wallpaperChoice->addItem(QStringLiteral("테마에 맞추기"), QStringLiteral("auto"));
        wallpaperChoice->addItem(QStringLiteral("현재 배경 유지"), QStringLiteral("keep"));
        wallpaperChoice->addItem(QStringLiteral("Lumen · 실버"), QStringLiteral("lumen-light"));
        wallpaperChoice->addItem(QStringLiteral("Lumen · 미드나이트"), QStringLiteral("lumen-dark"));
        wallpaperChoice->addItem(QStringLiteral("Shizuku · 펄"), QStringLiteral("shizuku-light"));
        wallpaperChoice->addItem(QStringLiteral("Shizuku · 사파이어"), QStringLiteral("shizuku-dark"));
        syncWallpaperChoice();
        connect(wallpaperChoice, qOverload<int>(&QComboBox::activated), this, [this](int index) {
            applyTheme(azureFamily(), azureVariant(), wallpaperChoice->itemData(index).toString());
        });
        auto *wallRow = new QHBoxLayout;
        wallRow->addWidget(note(QStringLiteral("배경화면"), Tokens::body));
        wallRow->addStretch();
        wallRow->addWidget(wallpaperChoice);
        theme->body()->addWidget(featured);
        theme->body()->addLayout(wallRow);
        auto *restore = new Button(QStringLiteral("기본 테마로 (Azure 라이트)"), Variant::Secondary, QStringLiteral("refresh"));
        resetTheme = restore;
        dockAction = new Button(QStringLiteral("하단 독 분리"), Variant::Secondary, QStringLiteral("display"));
        syncWallpaperChoice();
        connect(dockAction, &QPushButton::clicked, this, [this] {
            QFile file(QDir::homePath() + QStringLiteral("/.config/kokage/azure.json"));
            const bool split = file.open(QIODevice::ReadOnly) && QJsonDocument::fromJson(file.readAll()).object()["prior_panel"].isObject();
            applyTheme(azureFamily(), azureVariant(), {}, split ? QStringLiteral("off") : QStringLiteral("on"));
        });
        connect(restore, &QPushButton::clicked, this, [this] {
            modeChoice->setCurrentIndex(0);
            for (auto *tile : std::as_const(familyTiles)) tile->setMode(QStringLiteral("light"));
            applyTheme("azure", "light", "auto");
        });
        auto *actions = new QHBoxLayout;
        actions->addWidget(restore);
        actions->addWidget(dockAction);
        actions->addStretch();
        theme->body()->addLayout(actions);
        auto *all=new Button(QStringLiteral("다른 테마 보기"),Variant::Secondary,QStringLiteral("chevron-down"));
        grid->hide();
        connect(all,&QPushButton::clicked,this,[grid,all]{
            bool expand=grid->isHidden();
            grid->setVisible(expand);
            all->setText(expand ? QStringLiteral("다른 테마 접기") : QStringLiteral("다른 테마 보기"));
            all->setIconName(expand ? QStringLiteral("chevron-up") : QStringLiteral("chevron-down"));
        });
        theme->body()->addWidget(all,0,Qt::AlignLeft);
        theme->body()->addWidget(grid);
        theme->body()->addWidget(note(QStringLiteral("패널 배치는 다시 로그인하면 적용됩니다. 배경을 함께 바꾸려면 ‘테마에 맞추기’를 선택하세요.")));
        modeChoice->onChanged = [this](int index) {
            const QString mode = index == 1 ? QStringLiteral("dark") : QStringLiteral("light");
            for (auto *tile : std::as_const(familyTiles)) tile->setMode(mode);
            applyTheme(azureFamily(), mode);
        };
        updateCurrentTheme(family, variant);
        page->content()->addWidget(theme);
        auto *more = new Card(QStringLiteral("글꼴 · 아이콘"));
        more->addRow(toolRow(QStringLiteral("글꼴 · 아이콘 · Qt / GTK 스타일"), QStringLiteral("기본 글꼴은 Pretendard입니다"), "lxqt-config-appearance"));
        auto *scale = new Button(QStringLiteral("디스플레이 · 배율"), Variant::Secondary, QStringLiteral("chevron-right"));
        connect(scale, &QPushButton::clicked, this, [this] { nav->setCurrentIndex(ids.indexOf("display")); pages->setCurrentIndex(ids.indexOf("display")); });
        more->addRow(new SettingRow(QStringLiteral("화면 배율"), QStringLiteral("디스플레이 페이지로 옮겼습니다"), scale));
        page->content()->addWidget(more);
        // Taskbar: real controls only through kokage-taskbar (BACKENDS.md §3).
        // Without it, the current layout is shown read-only, labelled as such.
        addBackendArea("appearance", page->content());
        if (!backendAvailable("appearance")) {
            auto *bar = new Card(QStringLiteral("작업 표시줄"), QStringLiteral("현재 설정 (읽기 전용)"));
            QSettings panel(QStandardPaths::writableLocation(QStandardPaths::ConfigLocation) + QStringLiteral("/lxqt/panel.conf"), QSettings::IniFormat);
            const QString first = panel.value(QStringLiteral("General/panels")).toString().section(QLatin1Char(','), 0, 0).trimmed();
            const QString position = panel.value(first + QStringLiteral("/position"), QStringLiteral("Bottom")).toString();
            const int pinned = panel.value(QStringLiteral("quicklaunch/apps/size"), 0).toInt();
            auto *facts = new PropertyList;
            facts->addRow(QStringLiteral("위치"), position.compare(QLatin1String("Top"), Qt::CaseInsensitive) == 0 ? QStringLiteral("위") : QStringLiteral("아래"));
            facts->addRow(QStringLiteral("높이 · 아이콘"), QStringLiteral("%1px · %2px").arg(panel.value(first + QStringLiteral("/panelSize"), 48).toInt())
                                                                          .arg(panel.value(first + QStringLiteral("/iconSize"), 28).toInt()));
            facts->addRow(QStringLiteral("자동 숨김"), panel.value(first + QStringLiteral("/hidable"), false).toBool() ? QStringLiteral("켜짐") : QStringLiteral("꺼짐"));
            facts->addRow(QStringLiteral("고정 앱"), QStringLiteral("%1개 · 아이콘을 오른쪽 클릭해 고정 해제").arg(pinned));
            bar->body()->addWidget(facts);
            bar->body()->addWidget(note(QStringLiteral("크기 · 위치 · 자동 숨김 · 아이콘 크기와 간격의 직접 조절은 아직 연결되지 않았습니다. 지금은 작업 표시줄을 오른쪽 클릭 → ‘패널 설정’에서 바꿀 수 있습니다.")));
            page->content()->addWidget(bar);
        }
        {
            // Top bar words: the user's own name for each pinned app (e.g. Steam → 게임).
            // Stored in ~/.config/kokage/top-bar-names.conf; the bar repaints on change.
            auto *names = new Card(QStringLiteral("상단 바 이름"), QStringLiteral("고정한 앱을 상단 바에 어떤 말로 보여줄지 정합니다"));
            const QString config = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation);
            QSettings panel(config + QStringLiteral("/lxqt/panel.conf"), QSettings::IniFormat);
            const int count = panel.value(QStringLiteral("quicklaunch/apps/size"), 0).toInt();
            const QString store = config + QStringLiteral("/kokage/top-bar-names.conf");
            int shown = 0;
            for (int i = 1; i <= count; ++i) {
                const QString path = panel.value(QStringLiteral("quicklaunch/apps/%1/desktop").arg(i)).toString();
                if (path.isEmpty()) continue;
                const QString id = QFileInfo(path).completeBaseName();
                QSettings desktop(path, QSettings::IniFormat);
                desktop.beginGroup(QStringLiteral("Desktop Entry"));
                const QString appTitle = desktop.value(QStringLiteral("Name[ko]"), desktop.value(QStringLiteral("Name"), id)).toString();
                QSettings saved(store, QSettings::IniFormat);
                auto *field = new QLineEdit(saved.value(QStringLiteral("Names/") + id).toString());
                field->setPlaceholderText(QStringLiteral("기본 이름 그대로"));
                field->setMaxLength(12);
                field->setMinimumWidth(180);
                connect(field, &QLineEdit::editingFinished, field, [field, store, id] {
                    QDir().mkpath(QFileInfo(store).path());
                    QSettings file(store, QSettings::IniFormat);
                    const QString value = field->text().trimmed();
                    if (value.isEmpty()) file.remove(QStringLiteral("Names/") + id);
                    else file.setValue(QStringLiteral("Names/") + id, value);
                    file.sync();
                });
                names->addRow(new SettingRow(appTitle, QStringLiteral("예: 게임, 작업, 메모"), field));
                ++shown;
            }
            if (!shown) names->body()->addWidget(note(QStringLiteral("고정한 앱이 없습니다.")));
            names->body()->addWidget(note(QStringLiteral("다른 앱을 고정하려면 시작 메뉴에서 앱을 상단 바로 끌어다 놓으세요. 고정을 풀려면 상단 바의 이름을 오른쪽 클릭하세요.")));
            page->content()->addWidget(names);
        }
        {
            // Desktop clock (kokage-desktop-clock): on unless the off marker exists.
            auto *desk = new Card(QStringLiteral("바탕화면"), QStringLiteral("왼쪽 아래 시계와 배터리 요약"));
            const QString marker = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + QStringLiteral("/kokage/desktop-clock-off");
            auto *toggle = new Switch;
            toggle->setChecked(!QFile::exists(marker));
            connect(toggle, &QAbstractButton::clicked, toggle, [marker](bool on) {
                if (on) {
                    QFile::remove(marker);
                    QProcess::startDetached(QStringLiteral("kokage-desktop-clock"), {});
                } else {
                    QDir().mkpath(QFileInfo(marker).path());
                    QFile file(marker);
                    if (file.open(QIODevice::WriteOnly)) file.close();
                    QProcess::execute(QStringLiteral("pkill"), {QStringLiteral("-x"), QStringLiteral("kokage-desktop-")});
                }
            });
            desk->addRow(new SettingRow(QStringLiteral("시계 표시"), QStringLiteral("1분에 한 번만 깨어나 시각과 배터리를 바꿉니다."), toggle));
            page->content()->addWidget(desk);
        }
        page->content()->addWidget(note(QStringLiteral("색 모드는 열린 Kokage·LXQt 앱에 바로 적용됩니다. Firefox 같은 GTK 앱과 QTerminal의 글자 색은 다시 열면 바뀝니다. OLED의 전력 효과는 실제 노트북에서 따로 측정해야 합니다.")));
        page->finish();
    }

    void buildApps() {
        auto *page = addPage("apps", "grid", "기본 앱", "기본 앱", QStringLiteral("Kokage에 들어 있는 앱"));
        auto *card = new Card;
        const QList<QStringList> apps = {{"파일", "kokage-files", "folder"}, {"문서 · KWrite", "kokage-notes", "file"},
                                         {"사진 · LXImage-Qt", "lximage-qt", "image"}, {"PDF · qpdfview", "qpdfview", "file"},
                                         {"압축 · LXQt Archiver", "lxqt-archiver", "package"}, {"터미널 · QTerminal", "qterminal", "terminal"},
                                         {"웹 · Firefox ESR", "firefox-esr", "globe"}, {"계산기 · Qalculate!", "qalculate-qt", "grid"},
                                         {"화면 캡처 · Kokage 캡처", "kokage-capture", "camera"}, {"동영상 · mpv", "mpv", "video"}};
        for (const auto &app : apps) {
            const QStringList args = app[1] == "mpv" ? QStringList{"--player-operation-mode=pseudo-gui"}
                                   : app[1] == "kokage-capture" ? QStringList{"--editor"} : QStringList{};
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
        // Kokage online update (BACKENDS.md §3, kokage-update). Without the
        // backend only the installed version is shown, read from the image.
        addBackendArea("updates", page->content());
        if (!backendAvailable("updates")) {
            auto *kokage = new Card(QStringLiteral("Kokage 업데이트"), QStringLiteral("Kokage 자체 업데이트 (Debian 패키지와 별도)"));
            auto *facts = new PropertyList;
            facts->addRow(QStringLiteral("설치된 Kokage"), installedRelease());
            kokage->body()->addWidget(facts);
            kokage->body()->addWidget(new StateView(StateView::Kind::Unsupported, QStringLiteral("온라인 업데이트는 아직 연결되지 않았습니다"),
                QStringLiteral("최신 버전 확인 · 변경 내역 · 설치 · 되돌리기는 업데이트 서비스가 준비되면 이곳에 나타납니다. "
                               "Debian 보안 업데이트는 아래에서 지금도 받을 수 있습니다."), true));
            page->content()->addWidget(kokage);
        }
        auto *software = new Card(QStringLiteral("Debian 패키지 업데이트"), QStringLiteral("공식 Debian Stable · 보안 저장소"));
        updateCount = text({});
        software->body()->addWidget(updateCount);
        auto *open = tool(QStringLiteral("소프트웨어 설치 · 보안 업데이트"), available("kokage-store") ? "kokage-store" : "synaptic-pkexec", {}, Variant::Primary, QStringLiteral("download"));
        auto *row = new QHBoxLayout;
        row->addWidget(open);
        auto *security = new Button(QStringLiteral("보안 및 보호"), Variant::Secondary);
        row->addWidget(security);
        connect(security, &QPushButton::clicked, this, [this] { showPage("security"); });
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
        if (nav && navScroll) {
            nav->setCompact(event->size().width() < 760);
            // The scroll container used to keep its initial 224 px width even
            // after the actual sidebar collapsed to 56 px at HiDPI/narrow sizes.
            const int width = nav->width() + navScroll->style()->pixelMetric(QStyle::PM_ScrollBarExtent);
            if (navScroll->width() != width) navScroll->setFixedWidth(width);
        }
    }
    void changeEvent(QEvent *event) override {
        QMainWindow::changeEvent(event);
        // Top-level windows do not always receive ApplicationPaletteChange; the
        // Kokage style also sends ThemeChange after a live theme switch.
        if (event->type() == QEvent::ApplicationPaletteChange && centralWidget()) refreshAppearance();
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
    bool event(QEvent *event) override {
        if (event->type() == QEvent::ThemeChange && centralWidget()) refreshAppearance();
        return QMainWindow::event(event);
    }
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
        nav->setHeading(QStringLiteral("Kokage"), QStringLiteral("시스템 설정"));
        navScroll = new QScrollArea;
        navScroll->setObjectName(QStringLiteral("kokageNavigationScroll"));
        navScroll->setWidget(nav);
        navScroll->setWidgetResizable(true);
        navScroll->setFrameShape(QFrame::NoFrame);
        navScroll->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
        navScroll->setSizePolicy(QSizePolicy::Fixed, QSizePolicy::Expanding);
        navScroll->setFixedWidth(nav->width() + navScroll->style()->pixelMetric(QStyle::PM_ScrollBarExtent));
        navScroll->viewport()->setAutoFillBackground(false);
        outer->addWidget(navScroll);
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
        auto *security = addPage("security", "shield", "보안 및 보호", "보안 및 보호", {}, nullptr, true);
        securityPage = new SecurityPage(sandbox);
        security->content()->addWidget(securityPage);
        security->finish();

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
    bool navigationLayoutCorrect() const {
        if (!nav || !navScroll) return false;
        const bool shouldCompact = width() < 760;
        const int desired = (shouldCompact ? Tokens::sidebarCollapsed : Tokens::sidebarWidth)
                            + navScroll->style()->pixelMetric(QStyle::PM_ScrollBarExtent);
        return nav->compact() == shouldCompact && navScroll->width() == desired &&
               pages->width() >= width() - desired - 2;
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
    if (geteuid() == 0) {
        qCritical("Kokage Control Center must run as a regular user.");
        return 1;
    }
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
            if (!window.navigationLayoutCorrect()) {
                qCritical("compact navigation container did not match the window width");
                timer->stop();
                QApplication::exit(4);
                return;
            }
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
