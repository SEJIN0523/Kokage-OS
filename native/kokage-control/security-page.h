#pragma once

#include <QtWidgets>
#include <utility>
#include "widgets.h"

class SecurityPage final : public QWidget {
    using Button = KokageUi::Button;
    using Card = KokageUi::Card;
    QProcess process;
    QTimer elapsed;
    QTimer deadline;
    QElapsedTimer clock;
    QString task;
    QByteArray pending;
    QStringList scanNotes;
    QLabel *summary;
    QLabel *updates;
    QLabel *firewall;
    QLabel *protection;
    QLabel *database;
    QLabel *activity;
    QPlainTextEdit *details;
    Button *cancel;
    QList<Button *> controls;
    QComboBox *protocol;
    QComboBox *rule;
    QSpinBox *port;
    bool sandbox;
    bool cancelled = false;
    bool timedOut = false;
    bool scanStale = false;
    bool scanLimit = false;
    int scanned = -1;
    int detected = -1;
    int scanErrors = 0;
    int processed = 0;
    int reportedSkipped = 0;

    static QLabel *label(Card *card, const QString &value = QStringLiteral("미검증")) {
        auto *line = KokageUi::note(value);
        line->setTextFormat(Qt::PlainText);
        line->setTextInteractionFlags(Qt::TextSelectableByMouse | Qt::TextSelectableByKeyboard);
        card->body()->addWidget(line);
        return line;
    }
    template<class Callback>
    void button(QBoxLayout *row, const QString &title, Callback action) {
        auto *item = new Button(title, Button::Variant::Secondary);
        controls.push_back(item);
        row->addWidget(item);
        row->addStretch();
        connect(item, &QPushButton::clicked, this, action);
        item->setEnabled(!sandbox);
    }
    static QHBoxLayout *actions(Card *card) {
        auto *row = new QHBoxLayout;
        card->body()->addLayout(row);
        return row;
    }
    static QString state(const QJsonObject &unit) {
        if (unit["LoadState"].toString() != "loaded") return QStringLiteral("미검증");
        const auto value = unit["ActiveState"].toString();
        if (value == "failed" || unit["Result"].toString() == "exit-code") return QStringLiteral("오류");
        if (value == "activating") return QStringLiteral("진행 중");
        if (value == "active") return QStringLiteral("활성");
        if (value == "inactive") return QStringLiteral("비활성");
        return QStringLiteral("미검증");
    }
    static QString count(const QJsonValue &value) {
        return value.isDouble() ? QString::number(value.toInt()) : QStringLiteral("미검증");
    }
    void setBusy(bool busy) {
        for (auto *item : std::as_const(controls)) item->setEnabled(!busy && !sandbox);
        cancel->setEnabled(busy && task == "scan");
    }
    void start(const QString &operation, const QString &program, const QStringList &args, int timeout) {
        if (sandbox || !task.isEmpty()) return;
        task = operation;
        pending.clear();
        cancelled = timedOut = false;
        if (task == "scan") {
            scanStale = scanLimit = false;
            scanned = detected = -1;
            scanErrors = processed = reportedSkipped = 0;
            scanNotes.clear();
            details->clear();
            clock.start();
            elapsed.start();
        }
        setBusy(true);
        if (operation != "status") activity->setText(QStringLiteral("작업 중…"));
        if (timeout) deadline.start(timeout);
        process.start(program, args);
    }
    void privileged(const QStringList &args) {
        start("write", "/usr/bin/pkexec", QStringList{"/usr/lib/kokage/security-firewall"} + args, 150000);
    }
    void scan(const QStringList &args) {
        start("scan", "/usr/bin/kokage-security", QStringList{"scan"} + args, 0);
    }
    void selectScan(bool directory) {
        const auto path = directory ? QFileDialog::getExistingDirectory(this, QStringLiteral("검사할 폴더 또는 외장 장치 선택"))
                                    : QFileDialog::getOpenFileName(this, QStringLiteral("검사할 파일 선택"));
        if (!path.isEmpty()) scan({"custom", path});
    }
    void parseScan(const QString &line) {
        static const QRegularExpression result(R"(^(Scanned files|Infected files|Total errors):\s*(\d+)$)");
        const auto match = result.match(line.trimmed());
        if (match.hasMatch()) {
            const auto value = match.captured(2).toInt();
            if (match.captured(1) == "Scanned files") scanned = value;
            if (match.captured(1) == "Infected files") detected = value;
            if (match.captured(1) == "Total errors") scanErrors = value;
        }
        scanStale |= line == "KOKAGE_STALE_DATABASE";
        const bool skip = line.contains("excluded", Qt::CaseInsensitive) || line.endsWith("Skipped");
        reportedSkipped += skip;
        scanLimit |= line.contains("Heuristics.Limits.Exceeded") || skip;
        processed += line.endsWith(": OK") || line.endsWith(" FOUND") || line.endsWith(" ERROR");
        if (skip || line.endsWith(" FOUND") || line.endsWith(" ERROR") || line.startsWith("ERROR:") || line.startsWith("WARNING:")) {
            if (scanNotes.size() == 40) scanNotes.removeFirst();
            scanNotes << line.left(500);
        }
    }
    void read() {
        pending += process.readAll();
        if (task == "scan") {
            qsizetype end;
            qsizetype start = 0;
            while ((end = pending.indexOf('\n', start)) >= 0) {
                parseScan(QString::fromUtf8(pending.constData() + start, end - start));
                start = end + 1;
            }
            pending.remove(0, start);
        }
        if (pending.size() > 128 * 1024) pending = pending.right(128 * 1024);
    }
    void render(const QJsonObject &data) {
        const auto policy = data["apt"].toObject();
        const auto trust = data["apt_trust"].toString();
        summary->setText(QStringLiteral("APT 서명 정책 · %1\n상태는 조회 시점 기준입니다.")
            .arg(trust == "default-verification" ? QStringLiteral("기본 검증 사용 · 개별 패키지 서명 결과는 설치 도구에서 확인")
                 : trust == "unsafe" ? QStringLiteral("오류 · 서명 우회 설정 감지") : QStringLiteral("미검증")));
        updates->setText(QStringLiteral("보안 자동 적용 · %1\nAPT 예약 · %2\n최근 작업 시각 · %3\n마지막 자동 패키지 적용 · %4\n작업 상태 · %5\n재부팅 · %6")
            .arg(policy["AUTO"].toString() == "1" ? QStringLiteral("매일 · Debian 보안")
                 : policy.contains("AUTO") ? QStringLiteral("설정 확인 필요") : QStringLiteral("미검증"),
                 state(data["timer"].toObject()), data["apt_stamp"].toString(QStringLiteral("미검증")),
                 data["security_installed"].toString(QStringLiteral("조회 가능한 적용 이력 없음")),
                 state(data["apt_job"].toObject()), data["reboot_requested"].toBool() ? QStringLiteral("재부팅이 필요합니다")
                    : QStringLiteral("재부팅 요구 표식 없음")));
        QStringList rows;
        const auto current = data["ports"].toArray();
        for (const auto &value : current) {
            const auto row = value.toArray();
            if (row.size() == 3) rows << QStringLiteral("%1 %2 · %3").arg(row[0].toString().toUpper(), count(row[1]),
                row[2].toString() == "allow" ? QStringLiteral("허용") : QStringLiteral("차단"));
        }
        firewall->setText(QStringLiteral("Kokage 적용 단위 · %1\n마지막 적용 규칙 · %2")
            .arg(state(data["firewall"].toObject()), rows.isEmpty() ? (data["ports"].isArray() ? QStringLiteral("기본값")
                : QStringLiteral("미검증")) : rows.join('\n')));
        const auto aa = data["apparmor"].toObject();
        const auto profiles = aa["profiles"].toObject();
        protection->setText(QStringLiteral("AppArmor 커널 · %1\n적용 프로필 %2개 · complain %3개\nFirefox·Store 프로세스 적용 여부는 개별 확인이 필요합니다.")
            .arg(aa["enabled"].isBool() ? (aa["enabled"].toBool() ? QStringLiteral("활성") : QStringLiteral("비활성")) : QStringLiteral("미검증"),
                 count(profiles["enforce"]), count(profiles["complain"])));
        const auto defs = data["signatures"].toObject();
        const auto db = defs["database"].toString();
        database->setText(QStringLiteral("%1\n정의 · %2\n정의 빌드 시각 · %3\n갱신 작업 · %4")
            .arg(defs["engine"].toString(QStringLiteral("엔진 미검증")), db == "available" ? QStringLiteral("확인됨")
                : db == "stale" ? QStringLiteral("주의 · 7일 초과") : db == "missing" ? QStringLiteral("정의 파일 없음") : QStringLiteral("미검증"),
                defs["built"].toString(QStringLiteral("미검증")), state(data["definitions_job"].toObject())));
    }
    void report(const QJsonObject &data) {
        QStringList rows{QStringLiteral("패키지 파일 차이 · %1\n구성 차이는 정상 사용자 변경일 수 있습니다.").arg(count(data["dpkg_differences"])),
                         QStringLiteral("dpkg 상태 · %1").arg(data["dpkg_audit"].isBool() ? (data["dpkg_audit"].toBool()
                             ? QStringLiteral("주의 · 미완료 구성") : QStringLiteral("정상 · 미완료 구성 보고 없음")) : QStringLiteral("미검증")),
                         QStringLiteral("자동 시작 항목 · %1\n활성화된 서비스 · %2").arg(count(data["autostarts"]), count(data["enabled"])),
                         QStringLiteral("표시 가능한 인증 실패/로그인 기록 · %1 / %2").arg(count(data["auth_failures_visible"]), count(data["login_events_visible"]))};
        for (const auto &key : {"permissions", "listen", "running"}) {
            QStringList values;
            for (const auto &value : data[key].toArray()) values << value.toString();
            const auto title = QByteArray(key) == "permissions" ? QStringLiteral("시스템 파일 권한 주의 항목")
                : QByteArray(key) == "listen" ? QStringLiteral("수신 주소·포트 (외부 도달 여부는 방화벽 경로에 따름)") : QStringLiteral("실행 서비스");
            rows << title + "\n" + (data[key].isArray() ? (values.isEmpty() ? QStringLiteral("해당 항목 없음") : values.join('\n')) : QStringLiteral("미검증"));
        }
        details->setPlainText(rows.join("\n\n"));
    }
    void finish(int code, QProcess::ExitStatus exit) {
        read();
        deadline.stop();
        elapsed.stop();
        const auto completed = std::exchange(task, QString());
        setBusy(false);
        if (completed == "status") {
            if (code == 0 && exit == QProcess::NormalExit) render(QJsonDocument::fromJson(pending).object());
            else summary->setText(QStringLiteral("미검증 · 보안 상태를 조회할 수 없습니다."));
        } else if (completed == "profiles" && code == 0 && exit == QProcess::NormalExit) {
            const auto data = QJsonDocument::fromJson(pending).object();
            const auto modes = data["profiles"].toObject();
            const auto apps = data["applications"].toObject();
            QStringList text{QStringLiteral("로드된 정책 · enforce %1 · complain %2").arg(count(modes["enforce"]), count(modes["complain"]))};
            for (const auto &name : {"firefox-esr", "kokage-store"}) {
                const auto known = apps[name].toObject();
                if (known.isEmpty()) continue;
                const auto total = known["enforce"].toInt() + known["complain"].toInt() + known["unconfined"].toInt() + known["unknown"].toInt();
                text << (total ? QStringLiteral("%1 · 적용 %2 · complain %3 · 미적용 %4 · 미확인 %5")
                                      .arg(QString::fromLatin1(name), count(known["enforce"]), count(known["complain"]),
                                           count(known["unconfined"]), count(known["unknown"]))
                               : QStringLiteral("%1 · 실행 중인 프로세스 미확인").arg(QString::fromLatin1(name)));
            }
            protection->setText(text.join('\n'));
            activity->setText(QStringLiteral("애플리케이션 보호 상태 조회 완료"));
        } else if (completed == "scan") {
            if (!pending.isEmpty()) parseScan(QString::fromUtf8(pending));
            const bool failed = exit != QProcess::NormalExit || code > 1 || scanErrors > 0 || scanned < 0;
            const auto result = cancelled ? QStringLiteral("취소됨 · 일부 파일 미검사") : failed ? QStringLiteral("오류 · 검사가 완료되지 않았습니다")
                : code == 1 ? QStringLiteral("주의 · 탐지 또는 검사 한계 신호")
                : scanLimit || scanStale || scanned == 0 ? QStringLiteral("주의 · 정의 또는 검사 범위에 제한이 있습니다")
                : QStringLiteral("검사 완료 · 보고된 탐지 없음");
            activity->setText(QStringLiteral("%1\n경과 %2초 · 검사 파일 %3 · 탐지/제한 신호 %4 · 오류 %5 · 보고된 제외 %6")
                .arg(result).arg(clock.elapsed() / 1000).arg(scanned < 0 ? QStringLiteral("미확인") : QString::number(scanned),
                    detected < 0 ? QStringLiteral("미확인") : QString::number(detected)).arg(scanErrors).arg(reportedSkipped));
            if (failed && scanNotes.isEmpty() && !pending.trimmed().isEmpty()) scanNotes << QString::fromUtf8(pending).left(500);
            details->setPlainText(scanNotes.join('\n'));
        } else if (completed == "diagnose" && code == 0 && exit == QProcess::NormalExit) {
            report(QJsonDocument::fromJson(pending).object());
            activity->setText(QStringLiteral("요청형 진단 완료 · 결과는 이 화면에만 표시됩니다."));
        } else if (completed == "write" && code == 0 && exit == QProcess::NormalExit) {
            activity->setText(QStringLiteral("요청됨 · 아래 상태에서 결과를 확인하세요."));
            refresh();
        } else {
            activity->setText(timedOut ? QStringLiteral("제한 시간을 넘겼습니다") : QStringLiteral("오류 또는 관리자 인증 취소"));
            if (!pending.trimmed().isEmpty()) details->setPlainText(QString::fromUtf8(pending).left(500));
        }
    }

public:
    explicit SecurityPage(bool preview) : sandbox(preview) {
        auto *column = new QVBoxLayout(this);
        column->setContentsMargins(0, 0, 0, 0);
        column->setSpacing(16);
        auto add = [column](const QString &title) {
            auto *card = new Card(title);
            column->addWidget(card);
            return card;
        };
        auto *overview = add(QStringLiteral("보호 상태 · 소프트웨어 서명"));
        summary = label(overview);
        button(actions(overview), QStringLiteral("상태 새로 고침"), [this] { refresh(); });
        updates = label(add(QStringLiteral("자동 보안 업데이트")));
        auto *net = add(QStringLiteral("방화벽"));
        firewall = label(net);
        auto *form = new QFormLayout;
        protocol = new QComboBox;
        protocol->addItems({"TCP", "UDP"});
        port = new QSpinBox;
        port->setRange(1, 65535);
        rule = new QComboBox;
        rule->addItem(QStringLiteral("허용"), "allow");
        rule->addItem(QStringLiteral("차단"), "block");
        rule->addItem(QStringLiteral("지우기"), "remove");
        form->addRow(QStringLiteral("프로토콜"), protocol);
        form->addRow(QStringLiteral("포트"), port);
        form->addRow(QStringLiteral("규칙"), rule);
        net->body()->addLayout(form);
        button(actions(net), QStringLiteral("포트 규칙 적용"), [this] {
            privileged({"edit", protocol->currentText().toLower(), QString::number(port->value()), rule->currentData().toString()});
        });
        button(actions(net), QStringLiteral("기본 방화벽 복원"), [this] {
            if (QMessageBox::question(this, QStringLiteral("기본 방화벽 복원"), QStringLiteral("Kokage의 사용자 포트 예외를 모두 지울까요?")) == QMessageBox::Yes)
                privileged({"reset"});
        });
        auto *appProtection = add(QStringLiteral("애플리케이션 보호"));
        protection = label(appProtection);
        button(actions(appProtection), QStringLiteral("로드된 정책과 프로그램 적용 상태 확인"), [this] {
            start("profiles", "/usr/bin/pkexec", {"/usr/lib/kokage/security-firewall", "inspect-profiles"}, 120000);
        });
        auto *scanner = add(QStringLiteral("수동 악성코드 검사"));
        database = label(scanner);
        label(scanner, QStringLiteral("검사는 일반 사용자 권한으로 실행합니다. 심볼릭 링크, 다른 마운트 및 읽을 수 없는 파일은 검사 범위에서 빠질 수 있습니다. 엔진의 용량·깊이 제한이 있으며, 검사 결과가 악성코드 부재를 보장하지 않습니다."));
        button(actions(scanner), QStringLiteral("정의 갱신"), [this] { privileged({"refresh-signatures"}); });
        button(actions(scanner), QStringLiteral("빠른 검사 · 다운로드·문서·자동 시작"), [this] { scan({"quick"}); });
        button(actions(scanner), QStringLiteral("전체 검사 · 내 홈 폴더"), [this] { scan({"full"}); });
        button(actions(scanner), QStringLiteral("사용자 지정 · 파일"), [this] { selectScan(false); });
        button(actions(scanner), QStringLiteral("사용자 지정 · 폴더·외장 장치"), [this] { selectScan(true); });
        cancel = new Button(QStringLiteral("검사 취소"), Button::Variant::Secondary);
        cancel->setEnabled(false);
        scanner->body()->addWidget(cancel);
        connect(cancel, &QPushButton::clicked, this, [this] { cancelled = true; process.kill(); });
        auto *diagnostics = add(QStringLiteral("시스템 무결성 · 보안 활동"));
        button(actions(diagnostics), QStringLiteral("무결성·서비스·수신 포트 진단"), [this] {
            start("diagnose", "/usr/bin/kokage-security", {"diagnose"}, 240000);
        });
        activity = label(diagnostics, QStringLiteral("요청한 작업의 결과가 표시됩니다."));
        details = new QPlainTextEdit;
        details->setAccessibleName(QStringLiteral("검사 및 진단 세부 결과"));
        details->setReadOnly(true);
        details->setMinimumHeight(144);
        diagnostics->body()->addWidget(details);
        process.setProcessChannelMode(QProcess::MergedChannels);
        connect(&process, &QProcess::readyRead, this, [this] { read(); });
        connect(&process, qOverload<int, QProcess::ExitStatus>(&QProcess::finished), this, [this](int code, QProcess::ExitStatus exit) { finish(code, exit); });
        connect(&process, &QProcess::errorOccurred, this, [this](QProcess::ProcessError error) {
            if (error == QProcess::FailedToStart) finish(2, QProcess::CrashExit);
        });
        deadline.setSingleShot(true);
        connect(&deadline, &QTimer::timeout, this, [this] { timedOut = true; process.kill(); });
        elapsed.setInterval(1000);
        connect(&elapsed, &QTimer::timeout, this, [this] {
            activity->setText(QStringLiteral("검사 중 · %1초 · 엔진 처리 보고 %2개").arg(clock.elapsed() / 1000).arg(processed));
        });
    }

    ~SecurityPage() override {
        process.blockSignals(true);
        if (process.state() != QProcess::NotRunning) {
            process.kill();
            process.waitForFinished(1000);
        }
    }
    void refresh() { start("status", "/usr/bin/kokage-security", {"status"}, 95000); }
};
