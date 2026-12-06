// On-demand Qt 6 settings hub. Authentication and file operations stay upstream.
#include <QtWidgets>
#include <QProcess>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <QStorageInfo>

static QString sizeText(double bytes) {
    return bytes<0 ? QStringLiteral("정보 없음") : QLocale().formattedDataSize(qint64(bytes),2,QLocale::DataSizeTraditionalFormat);
}

class Control final : public QMainWindow {
    QListWidget *nav;
    QStackedWidget *pages;
    QHash<QString,QVBoxLayout *> layouts;
    QHash<QString,QWidget *> dataAreas;
    QHash<QString,QProcess *> pending;
    QList<QPushButton *> profileButtons;
    QPushButton *restoreProfile=nullptr;
    QStringList ids={"system","network","display","audio","appearance","profiles","hardware","power","storage","updates","apps"};
    QLabel *message;
    int changing=0;
    QLabel *label(const QString &text, QWidget *parent=nullptr) {
        auto *l=new QLabel(text,parent); l->setTextFormat(Qt::PlainText);
        l->setWordWrap(true); l->setTextInteractionFlags(Qt::TextSelectableByMouse); return l;
    }
    void launch(const QString &program, const QStringList &args={}) {
        // Re-evaluate the stock hardware condition after an adapter hotplug.
        if(program=="blueman-manager" || (program=="systemsettings" && args.contains("kcm_bluetooth")))
            QProcess::startDetached("systemctl",{"--user","start","mpris-proxy.service"});
        if (QStandardPaths::findExecutable(program).isEmpty() || !QProcess::startDetached(program,args))
            QMessageBox::warning(this,"실행할 수 없습니다", "필요한 프로그램이 설치되지 않았거나 실행에 실패했습니다.\n"+program);
    }
    QPushButton *action(QVBoxLayout *layout, const QString &text, const QString &program, const QStringList &args={}) {
        auto *b=new QPushButton(text); b->setMinimumHeight(34); b->setCursor(Qt::PointingHandCursor);
        b->setEnabled(!QStandardPaths::findExecutable(program).isEmpty());
        if (!b->isEnabled()) b->setToolTip("이 기능을 제공하는 프로그램이 설치되지 않았습니다.");
        connect(b,&QPushButton::clicked,this,[=,this]{launch(program,args);}); layout->addWidget(b); return b;
    }
    void asyncCommand(const QString &program,const QStringList &args,std::function<void(bool,QString)> done) {
        ++changing;
        auto *p=new QProcess(this); auto *timer=new QTimer(p); timer->setSingleShot(true);
        connect(timer,&QTimer::timeout,p,[p]{p->setProperty("timedOut",true);p->kill();});
        connect(p,qOverload<int,QProcess::ExitStatus>(&QProcess::finished),this,[p,done,this](int code,QProcess::ExitStatus status){
            const bool ok=code==0 && status==QProcess::NormalExit && !p->property("timedOut").toBool();
            changing=qMax(0,changing-1);
            done(ok,QString::fromUtf8(p->readAllStandardOutput()+p->readAllStandardError())); p->deleteLater();
        });
        connect(p,&QProcess::errorOccurred,this,[p,done,this](QProcess::ProcessError error){
            if(error==QProcess::FailedToStart){changing=qMax(0,changing-1);done(false,"프로그램을 실행할 수 없습니다.");p->deleteLater();}
        });
        timer->start(program=="kokage-azure"?40000:120000);p->start(program,args);
    }
    void volumeAction(const QJsonObject &v,bool remove) {
        const auto device=v["device"].toString();
        if (!QRegularExpression("^/dev/[A-Za-z0-9_./-]+$").match(device).hasMatch() || device.contains("..")) return;
        const auto mounts=v["mounts"].toArray();
        const bool mounted=!mounts.isEmpty();
        if (remove && QMessageBox::question(this,"저장장치 안전 제거","열린 파일을 저장하고 해당 장치의 프로그램을 닫으세요.\n"+device+"의 연결을 해제할까요?")!=QMessageBox::Yes) return;
        message->setText("장치 작업 중… 권한이 필요하면 시스템 인증 창에서 확인하세요.");
        asyncCommand("udisksctl",{remove ? "unmount" : "mount","--block-device",device},[=,this](bool ok,QString output){
            message->setText(ok ? (remove ? "마운트 해제 완료. 장치의 다른 볼륨도 확인한 뒤 분리하세요." : "마운트 완료") : "장치 작업 실패: "+output.left(500));
            refresh("storage");
            Q_UNUSED(mounted);
        });
    }
    void powerOff(const QJsonObject &v) {
        const auto device=v["device"].toString();
        if(v["system"].toBool() || !QRegularExpression("^/dev/[A-Za-z0-9_./-]+$").match(device).hasMatch() || device.contains(".."))return;
        if(QMessageBox::question(this,"USB 장치 안전 제거","파일을 저장하고 이 장치의 모든 볼륨을 먼저 마운트 해제하세요.\n"+device+"의 전원을 끌까요? 사용 중이면 작업이 거부됩니다.")!=QMessageBox::Yes)return;
        asyncCommand("udisksctl",{"power-off","--block-device",device},[this](bool ok,QString output){
            message->setText(ok?"안전 제거 완료. 장치를 분리할 수 있습니다.":"안전 제거 실패: "+output.left(500));refresh("storage");
        });
    }
    void render(const QString &id,const QJsonObject &data) {
        if(id=="profiles") {
            const bool supported=!data["capabilities"].toObject()["effects"].isNull() && !data.contains("error");
            for(auto *button:profileButtons)button->setEnabled(supported && !data["pending_recovery"].toBool());
            if(restoreProfile)restoreProfile->setEnabled(supported && (data["can_restore"].toBool() || data["pending_recovery"].toBool()));
        }
        auto *area=dataAreas[id]; auto *old=area->layout();
        if(old){while(auto *item=old->takeAt(0)){delete item->widget();delete item;}delete old;}
        auto *box=new QVBoxLayout(area);box->setContentsMargins(0,0,0,0);box->setSpacing(14);
        if(data.contains("error")) box->addWidget(label(data["error"].toString()));
        for(const auto &sectionValue:data["sections"].toArray()) {
            const auto section=sectionValue.toObject(); auto title=section["title"].toString();
            if(id=="system" && title!="시스템") continue;
            if(id=="power" && title=="시스템") continue;
            auto *group=new QGroupBox(title);auto *form=new QFormLayout(group);form->setVerticalSpacing(12);
            form->setFieldGrowthPolicy(QFormLayout::AllNonFixedFieldsGrow);
            form->setRowWrapPolicy(QFormLayout::WrapLongRows);
            for(const auto &rowValue:section["rows"].toArray()) {
                const auto row=rowValue.toArray(); if(row.size()==2)form->addRow(label(row[0].toString()),label(row[1].toString()));
            }
            box->addWidget(group);
        }
        if(id=="storage" && data.contains("volumes") && data["volumes"].toArray().isEmpty())
            box->addWidget(label("표시할 저장장치가 없습니다. 장치 연결과 드라이버 지원을 확인하세요."));
        for(const auto &value:data["volumes"].toArray()) {
            const auto v=value.toObject();const auto mounts=v["mounts"].toArray();
            const bool isUsb=v["removable"].toBool() || v["transport"].toString()=="usb";
            auto title=(isUsb ? QStringLiteral("외장 / USB · ") : QStringLiteral("내부 저장장치 · "))+v["device"].toString();
            auto *card=new QGroupBox(title);auto *l=new QVBoxLayout(card);
            l->addWidget(label(v["model"].toString()+"  "+sizeText(v["size"].toDouble(-1))+" · "+v["filesystem"].toString()+(v["readonly"].toBool()?" · 읽기 전용":"")));
            if(v["available"].isDouble()) {
                l->addWidget(label("남은 용량 "+sizeText(v["available"].toDouble())+" / "+sizeText(v["total"].toDouble())));
                auto *bar=new QProgressBar; bar->setRange(0,100);bar->setTextVisible(false);
                bar->setValue(qBound(0,int(100*(1-v["available"].toDouble()/qMax(1.0,v["total"].toDouble()))),100));l->addWidget(bar);
            }
            bool protectedVolume=v["system"].toBool();
            for(const auto &pathValue:mounts) {
                const auto path=pathValue.toString();
                l->addWidget(label(path));
                if(path=="/" || path=="/home" || path.startsWith("/boot") || path.startsWith("/usr") || path.startsWith("/var") || path=="/run" || path.startsWith("/run/live") || path==QDir::homePath() || QDir::homePath().startsWith(path+"/")) protectedVolume=true;
                action(l,"폴더 열기","pcmanfm-qt",{path});
            }
            if(v["filesystem"].toString()!="파일시스템 없음" && v["filesystem"].toString()!="swap" && !protectedVolume) {
                auto *b=new QPushButton(mounts.isEmpty()?"마운트":"안전 제거 준비 · 마운트 해제");l->addWidget(b);
                connect(b,&QPushButton::clicked,this,[=,this]{volumeAction(v,!mounts.isEmpty());});
            }
            if(isUsb && v["kind"].toString()=="disk" && !protectedVolume) {
                auto *eject=new QPushButton("USB 장치 안전 제거 · 전원 끄기");l->addWidget(eject);
                connect(eject,&QPushButton::clicked,this,[=,this]{powerOff(v);});
            }
            box->addWidget(card);
        }
        if(data.contains("note"))box->addWidget(label(data["note"].toString()));
    }
    void refresh(const QString &id) {
        if(!dataAreas.contains(id))return;
        if(pending.value(id)){pending[id]->kill();return;}
        auto *process=new QProcess(this);pending[id]=process;
        auto *timer=new QTimer(process);timer->setSingleShot(true);
        connect(timer,&QTimer::timeout,process,[process]{process->kill();});
        connect(process,qOverload<int,QProcess::ExitStatus>(&QProcess::finished),this,[=,this](int code,QProcess::ExitStatus status){
            pending.remove(id);
            const auto data=QJsonDocument::fromJson(process->readAllStandardOutput());
            render(id,code==0 && status==QProcess::NormalExit && data.isObject()?data.object():QJsonObject{{"error","정보 수집을 중단했습니다. 연결·권한을 확인하고 새로 고침하세요."}});
            process->deleteLater();
        });
        connect(process,&QProcess::errorOccurred,this,[=,this](QProcess::ProcessError error){
            if(error==QProcess::FailedToStart){pending.remove(id);render(id,{{"error","정보 수집기를 실행할 수 없습니다."}});process->deleteLater();}
        });
        if(id=="profiles")process->start("kokage-profile",{"status"});
        else process->start("python3",{"/usr/lib/kokage/control-data.py",id=="storage"?"storage":id=="network"?"network":"hardware"});
        timer->start(12000);
    }
protected:
    void closeEvent(QCloseEvent *event) override {
        if(changing>0) {
            message->setText("설정 또는 장치 작업을 마무리하는 중입니다. 인증 창에서 취소하거나 완료 후 닫아주세요.");
            event->ignore();return;
        }
        QMainWindow::closeEvent(event);
    }
public:
    explicit Control(const QString &initial) {
        const bool plasma=QFileInfo::exists("/usr/share/kokage/plasma-session");
        setWindowTitle("Kokage Control Center");setWindowIcon(QIcon::fromTheme("preferences-system"));setMinimumSize(640,440);
        const auto available=QGuiApplication::primaryScreen()->availableGeometry().size()-QSize(48,48);
        resize(qMax(640,qMin(880,available.width())),qMax(440,qMin(620,available.height())));
        auto *central=new QWidget;setCentralWidget(central);auto *outer=new QHBoxLayout(central);outer->setContentsMargins(16,16,16,16);outer->setSpacing(20);
        auto *left=new QVBoxLayout;auto *brand=label("Kokage\n설정");auto font=brand->font();font.setPointSizeF(18);font.setBold(true);brand->setFont(font);left->addWidget(brand);
        nav=new QListWidget;nav->setFixedWidth(170);nav->setFrameShape(QFrame::NoFrame);nav->setSpacing(3);left->addWidget(nav,1);outer->addLayout(left);
        pages=new QStackedWidget;outer->addWidget(pages,1);
        const QStringList titles={"시스템 정보","네트워크 · Bluetooth","디스플레이 · 밝기","오디오 · 입력","개인화","시스템 모드","하드웨어 진단","배터리 · 전원","내 컴퓨터","업데이트 · 복구","기본 앱"};
        for(int i=0;i<ids.size();++i) {
            auto *item=new QListWidgetItem(titles[i],nav);item->setSizeHint(QSize(155,36));
            auto *scroll=new QScrollArea;scroll->setWidgetResizable(true);scroll->setFrameShape(QFrame::NoFrame);
            auto *page=new QWidget;auto *layout=new QVBoxLayout(page);layout->setContentsMargins(4,0,12,12);layout->setSpacing(14);
            auto *heading=label(titles[i]);auto f=heading->font();f.setPointSizeF(17);f.setBold(true);heading->setFont(f);layout->addWidget(heading);
            if(ids[i]=="system" || ids[i]=="hardware" || ids[i]=="power" || ids[i]=="storage" || ids[i]=="network" || ids[i]=="profiles") {
                auto *refreshButton=new QPushButton("새로 고침 / 수집 취소");layout->addWidget(refreshButton);
                connect(refreshButton,&QPushButton::clicked,this,[=,this]{refresh(ids[i]);});
                dataAreas[ids[i]]=new QWidget;layout->addWidget(dataAreas[ids[i]]);
            }
            layouts[ids[i]]=layout;scroll->setWidget(page);pages->addWidget(scroll);
        }
        if(plasma) {
            action(layouts["network"],"Wi-Fi · 유선 연결 설정","systemsettings",{"kcm_networkmanagement"});
            action(layouts["network"],"Bluetooth 장치 관리","systemsettings",{"kcm_bluetooth"});
            action(layouts["display"],"화면 배치 · 해상도 · 배율","systemsettings",{"kcm_kscreen"});
            action(layouts["display"],"밝기 · 전원 설정","systemsettings",{"kcm_powerdevilprofilesconfig"});
        } else {
            action(layouts["network"],"Wi-Fi · 유선 연결 설정","nm-connection-editor");
            action(layouts["network"],"Bluetooth 장치 관리","blueman-manager");
            action(layouts["display"],"화면 배치 · 해상도 · 배율","lxqt-config-monitor");
            action(layouts["display"],"밝기 조절","lxqt-config-brightness");
        }
        layouts["display"]->addWidget(label("지원되는 밝기 장치만 조절할 수 있습니다. HiDPI 전체 적용에는 다시 로그인이 필요할 수 있습니다."));
        if(plasma) {
            action(layouts["audio"],"출력 · 입력 · 마이크","systemsettings",{"kcm_pulseaudio"});
            action(layouts["audio"],"키보드","systemsettings",{"kcm_keyboard"});
            action(layouts["audio"],"마우스 · 터치패드","systemsettings",{"kcm_mouse"});
        } else {
            action(layouts["audio"],"출력 · 입력 · 마이크","pavucontrol-qt");
            action(layouts["audio"],"키보드 · 마우스","lxqt-config-input");
        }
        action(layouts["audio"],"한국어 입력기 설정","fcitx5-config-qt");
        for(const auto &variant:{QStringLiteral("light"),QStringLiteral("dark")}) {
            auto *b=new QPushButton(variant=="light"?"Azure Light 적용":"Azure Dark 적용");layouts["appearance"]->addWidget(b);
            connect(b,&QPushButton::clicked,this,[=,this]{asyncCommand("kokage-azure",{variant},[this](bool ok,QString out){QMessageBox::information(this,ok?"개인화 적용":"적용 오류",out);});});
        }
        if(plasma)action(layouts["appearance"],"글꼴 · 아이콘 · 고급 개인화","systemsettings");
        else action(layouts["appearance"],"글꼴 · 아이콘 · Qt / GTK 스타일","lxqt-config-appearance");
        const QList<QStringList> modes={
            {"balanced","Balanced · 균형","기본 모드 · 자연스러운 효과와 반응속도"},
            {"performance","Performance · 빠른 반응","짧은 애니메이션 · 하드웨어 성능 정책은 별도"},
            {"eco","Eco · 효율","움직임 효과 절제 · 실기기 소비전력은 별도 측정"},
            {"lite","Lite · 간결","선택적 시각 효과 최소화 · 동일 데스크톱 유지"}};
        for(const auto &mode:modes) {
            auto *button=new QPushButton(mode[1]+"\n"+mode[2]);button->setMinimumHeight(54);
            button->setEnabled(false);profileButtons.append(button);layouts["profiles"]->addWidget(button);
            connect(button,&QPushButton::clicked,this,[this,mode]{
                asyncCommand("kokage-profile",{"set",mode[0]},[this](bool ok,QString output){
                    const auto data=QJsonDocument::fromJson(output.toUtf8()).object();
                    message->setText(ok?data["message"].toString():data["error"].toString("모드를 적용할 수 없습니다."));
                    refresh("profiles");
                });
            });
        }
        restoreProfile=new QPushButton("변경 전 화면 효과 설정 복원");restoreProfile->setEnabled(false);
        layouts["profiles"]->addWidget(restoreProfile);
        connect(restoreProfile,&QPushButton::clicked,this,[this]{
            if(QMessageBox::question(this,"화면 효과 복원","저장된 복원 지점의 화면 설정으로 돌아갑니다. 이후 수동으로 바꾼 관련 설정도 복원될 수 있습니다. 계속할까요?")!=QMessageBox::Yes)return;
            asyncCommand("kokage-profile",{"restore"},[this](bool ok,QString output){
                const auto data=QJsonDocument::fromJson(output.toUtf8()).object();
                message->setText(ok?data["message"].toString():data["error"].toString("복원할 수 없습니다."));refresh("profiles");
            });
        });
        layouts["appearance"]->addWidget(label("테마 변경 전 설정은 자동으로 백업합니다. 로그인 화면은 시스템 기본 Azure Dark를 사용합니다. OLED의 전력 효과는 실제 노트북에서 별도로 측정해야 합니다."));
        action(layouts["hardware"],"상세 진단 보고서","qterminal",{"-e","kokage-diagnostics","--interactive"});
        if(plasma) {
            action(layouts["power"],"자동 잠금 · 암호 설정","systemsettings",{"kcm_screenlocker"});
            action(layouts["power"],"절전 · 하드웨어 전원 정책","systemsettings",{"kcm_powerdevilprofilesconfig"});
        } else action(layouts["power"],"자동 잠금 · 절전 설정","lxqt-config-powermanagement");
        action(layouts["storage"],"PCManFM-Qt에서 장치 관리","pcmanfm-qt",{"computer:///"});
        action(layouts["updates"],"소프트웨어 설치 · 보안 업데이트","synaptic-pkexec");
        layouts["updates"]->addWidget(label("공식 Debian Stable / 보안 저장소를 사용합니다. 패키지 목록을 새로 고친 뒤 변경 내역을 확인해 적용하세요. 관리자 인증은 Polkit가 처리합니다. 설치·제거 중에는 전원을 끄지 마세요.\n\n복구: 부팅 메뉴의 고급 옵션에서 이전 커널이나 복구 모드를 선택할 수 있습니다. 중요한 파일을 먼저 백업하고, 복구·재설치 전 대상 디스크를 확인하세요. 이 Preview의 Secure Boot 및 기기별 호환성은 별도 확인이 필요합니다."));
        const QList<QStringList> apps={{"파일","kokage-files"},{"문서 · FeatherPad","featherpad"},{"사진 · LXImage-Qt","lximage-qt"},{"PDF · qpdfview","qpdfview"},{"압축 · LXQt Archiver","lxqt-archiver"},{"터미널 · QTerminal","qterminal"},{"웹 · Firefox ESR","firefox-esr"},{"계산기 · Qalculate!","qalculate-qt"},{"화면 캡처 · ScreenGrab","screengrab"}};
        for(const auto &a:apps)action(layouts["apps"],a[0],a[1]);
        action(layouts["apps"],"동영상 · mpv","mpv",{"--player-operation-mode=pseudo-gui"});
        for(auto *layout:layouts)layout->addStretch();
        message=new QLabel;message->setTextFormat(Qt::PlainText);message->setWordWrap(true);statusBar()->addWidget(message,1);
        connect(nav,&QListWidget::currentRowChanged,this,[this](int row){if(row>=0){pages->setCurrentIndex(row);refresh(ids[row]);}});
        nav->setCurrentRow(qMax(0,ids.indexOf(initial)));
    }
    ~Control() override {for(auto *p:findChildren<QProcess *>()){p->blockSignals(true);p->kill();p->waitForFinished(1000);}}
};

int main(int argc,char **argv) {
    QApplication app(argc,argv);app.setApplicationName("kokage-control");app.setOrganizationName("Kokage");
    QCommandLineParser parser;parser.addHelpOption();parser.addOption({"page","처음 열 설정 페이지","page","system"});parser.process(app);
    Control window(parser.value("page"));window.show();return app.exec();
}
