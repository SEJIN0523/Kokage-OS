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
    QString currentProfile;
    void appearance() {
        const auto p=qApp->palette();
        const auto bg=p.color(QPalette::Window).name(),surface=p.color(QPalette::Base).name();
        // Breeze's Mid role can be accent blue. Cards use Azure neutral edges;
        // reserve the accent for the selected mode, focus and progress.
        const auto edge=p.color(QPalette::Window).lightness()<128?QStringLiteral("#2B3B54"):QStringLiteral("#D7E3F0");
        const auto accent=p.color(QPalette::Highlight).name();
        const bool dark=p.color(QPalette::Window).lightness()<128;
        setStyleSheet(QStringLiteral(
            "QWidget#settingsRoot { background:%1; }"
            "QFrame[role=card], QPushButton[role=mode] { background:%2; border:1px solid %3; border-radius:10px; }"
            "QPushButton[role=mode]:hover { border-color:%4; }"
            "QPushButton[role=mode]:checked { background:%6; border:2px solid %4; }"
            "QLabel[role=modeBadge] { color:%4; font-weight:600; padding:2px 6px; border:1px solid %3; border-radius:5px; }"
            "QLabel[role=caption] { color:%8; }"
            "QListWidget#settingsNav { background:transparent; border:0; }"
            "QListWidget#settingsNav::item { padding:7px; border-radius:7px; }"
            "QListWidget#settingsNav::item:selected { background:%4; color:%5; }"
            "QScrollBar:vertical { background:%1; width:7px; margin:0; border:0; }"
            "QScrollBar::handle:vertical { background:%7; min-height:28px; border-radius:3px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { background:transparent; border:0; width:0; height:0; }"
            "QScrollBar::up-arrow:vertical, QScrollBar::down-arrow:vertical { image:none; background:transparent; border:0; width:0; height:0; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:transparent; border:0; }"
            "QAbstractScrollArea::corner { background:%1; border:0; }"
            "QLabel[role=muted] { color:%3; } QProgressBar { max-height:7px; border:0; border-radius:3px; }"
            "QProgressBar::chunk { background:%4; border-radius:3px; }")
            .arg(bg,surface,edge,accent,p.color(QPalette::HighlightedText).name(),
                 dark?"#253D60":"#DCEBFA",dark?"#52647C":"#91A5BC",dark?"#A8B9D1":"#52647C"));
    }
    QFrame *card(const QString &title,const QString &value,const QString &icon=QString()) {
        auto *frame=new QFrame;frame->setProperty("role","card");
        auto *box=new QVBoxLayout(frame);box->setContentsMargins(16,12,16,12);box->setSpacing(8);
        auto *row=new QHBoxLayout;
        if(!icon.isEmpty()) {auto *image=new QLabel;image->setPixmap(QIcon::fromTheme(icon).pixmap(22,22));row->addWidget(image);}
        auto *caption=label(title);caption->setProperty("role","caption");row->addWidget(caption,1);box->addLayout(row);
        auto *body=label(value);auto f=body->font();f.setPointSizeF(11);f.setWeight(QFont::DemiBold);body->setFont(f);box->addWidget(body);
        return frame;
    }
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
            currentProfile=data["mode"].toString();
            const bool supported=!data["capabilities"].toObject()["effects"].isNull() && !data.contains("error");
            for(auto *button:profileButtons) {
                button->setEnabled(supported && !data["pending_recovery"].toBool());
                button->setChecked(button->property("mode").toString()==data["mode"].toString());
                button->findChild<QLabel *>("currentState")->setVisible(button->isChecked());
                button->findChild<QLabel *>("recommendedState")->setVisible(button->property("mode").toString()==data["recommendation"].toString());
            }
            if(restoreProfile)restoreProfile->setEnabled(supported && (data["can_restore"].toBool() || data["pending_recovery"].toBool()));
        }
        auto *area=dataAreas[id]; auto *old=area->layout();
        if(old){while(auto *item=old->takeAt(0)){delete item->widget();delete item;}delete old;}
        auto *box=new QVBoxLayout(area);box->setContentsMargins(0,0,0,0);box->setSpacing(14);
        if(data.contains("error")) box->addWidget(label(data["error"].toString()));
        if(id=="profiles") {
            const auto mode=data["mode"].toString();
            const auto definitions=data["modes"].toObject();
            const auto selectedLabel=definitions[mode].toObject()["label"].toString(mode);
            const auto recommended=data["recommendation"].toString();
            const auto recommendedLabel=definitions[recommended].toObject()["label"].toString(recommended);
            auto *summary=card("기기에 맞는 추천","추천 · "+recommendedLabel,"preferences-system-performance");
            auto *l=qobject_cast<QVBoxLayout *>(summary->layout());
            l->addWidget(label("현재 사용 · "+selectedLabel+"  |  추천은 자동으로 적용되지 않습니다."));
            l->addWidget(label(data["recommendation_reason"].toString("자동 적용하지 않습니다. 사용자의 선택을 유지합니다.")));
            if(data["pending_recovery"].toBool())l->addWidget(label("이전 적용이 중단됐습니다. 저장된 설정을 먼저 복원하세요."));
            box->addWidget(summary);
            auto *details=new QToolButton;details->setText("감지된 하드웨어와 지원 범위");details->setCheckable(true);details->setToolButtonStyle(Qt::ToolButtonTextBesideIcon);details->setArrowType(Qt::RightArrow);box->addWidget(details);
            auto *extra=label(data["hardware_summary"].toString()+"\n하드웨어 전원 정책은 유지합니다. 자동 모드 전환은 꺼져 있습니다.");extra->hide();box->addWidget(extra);
            connect(details,&QToolButton::toggled,extra,[=](bool open){extra->setVisible(open);details->setArrowType(open?Qt::DownArrow:Qt::RightArrow);});
            return;
        }
        for(const auto &sectionValue:data["sections"].toArray()) {
            const auto section=sectionValue.toObject(); auto title=section["title"].toString();
            if(id=="system" && title!="시스템") continue;
            if(id=="power" && title!="배터리") continue;
            if(id=="hardware" && title=="배터리") continue;
            auto *group=new QWidget;auto *grid=new QGridLayout(group);grid->setContentsMargins(0,0,0,0);grid->setSpacing(12);
            auto *heading=label(title);auto f=heading->font();f.setBold(true);heading->setFont(f);grid->addWidget(heading,0,0,1,2);
            int index=0;
            for(const auto &rowValue:section["rows"].toArray()) {
                const auto row=rowValue.toArray();if(row.size()!=2)continue;
                const auto key=row[0].toString();
                const auto icon=title=="배터리"?"battery":key.contains("CPU")?"cpu":key.contains("GPU")?"video-display":key.contains("메모리")?"media-flash":"computer";
                auto *tile=card(key,row[1].toString(),icon);
                if(row[0].toString()=="충전량" || row[0].toString()=="건강도") {
                    bool ok=false;auto value=row[1].toString();value.remove('%');const double percent=value.toDouble(&ok);
                    if(ok){auto *bar=new QProgressBar;bar->setRange(0,100);bar->setValue(qBound(0,int(percent),100));bar->setTextVisible(false);tile->layout()->addWidget(bar);}
                }
                grid->addWidget(tile,1+index/2,index%2);++index;
            }
            box->addWidget(group);
        }
        if(id=="storage" && data.contains("volumes") && data["volumes"].toArray().isEmpty())
            box->addWidget(label("표시할 저장장치가 없습니다. 장치 연결과 드라이버 지원을 확인하세요."));
        for(const auto &value:data["volumes"].toArray()) {
            const auto v=value.toObject();const auto mounts=v["mounts"].toArray();
            const bool isUsb=v["removable"].toBool() || v["transport"].toString()=="usb";
            auto title=(isUsb ? QStringLiteral("외장 / USB · ") : QStringLiteral("내부 저장장치 · "))+v["device"].toString();
            auto *card=this->card(title,sizeText(v["size"].toDouble(-1)),isUsb?"drive-removable-media-usb":"drive-harddisk");auto *l=qobject_cast<QVBoxLayout *>(card->layout());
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
                action(l,"폴더 열기","kokage-files",{path});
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
    void changeEvent(QEvent *event) override {
        QMainWindow::changeEvent(event);
        if(event->type()==QEvent::ApplicationPaletteChange && centralWidget())appearance();
    }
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
        setWindowTitle("Kokage 설정");setWindowIcon(QIcon::fromTheme("preferences-system"));setMinimumSize(640,440);
        const auto available=QGuiApplication::primaryScreen()->availableGeometry().size()-QSize(48,48);
        resize(qMax(640,qMin(1000,available.width())),qMax(440,qMin(710,available.height())));
        auto *central=new QWidget;central->setObjectName("settingsRoot");setCentralWidget(central);auto *outer=new QHBoxLayout(central);outer->setContentsMargins(16,16,16,16);outer->setSpacing(16);
        auto *left=new QVBoxLayout;auto *brand=label("Kokage 설정");auto font=brand->font();font.setPointSizeF(15);font.setWeight(QFont::DemiBold);brand->setFont(font);left->addWidget(brand);left->addSpacing(16);
        nav=new QListWidget;nav->setObjectName("settingsNav");nav->setFixedWidth(180);nav->setFrameShape(QFrame::NoFrame);nav->setSpacing(4);nav->setIconSize(QSize(20,20));
        nav->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);nav->setTextElideMode(Qt::ElideRight);left->addWidget(nav,1);outer->addLayout(left);
        pages=new QStackedWidget;outer->addWidget(pages,1);
        const QStringList titles={"시스템 정보","네트워크 · Bluetooth","디스플레이 · 밝기","오디오 · 입력","개인화","시스템 모드","하드웨어 진단","배터리 · 전원","내 컴퓨터","업데이트 · 복구","기본 앱"};
        const QStringList icons={"computer","network-wireless","video-display","audio-volume-high","preferences-desktop-theme","preferences-system-performance","kokage-diagnostics","battery","drive-harddisk","system-software-update","applications-other"};
        for(int i=0;i<ids.size();++i) {
            const auto navigationTitle=ids[i]=="network"?QStringLiteral("네트워크"):ids[i]=="display"?QStringLiteral("디스플레이"):titles[i];
            auto *item=new QListWidgetItem(QIcon::fromTheme(icons[i]),navigationTitle,nav);item->setToolTip(titles[i]);item->setSizeHint(QSize(170,38));
            auto *scroll=new QScrollArea;scroll->setWidgetResizable(true);scroll->setFrameShape(QFrame::NoFrame);
            auto *page=new QWidget;auto *layout=new QVBoxLayout(page);layout->setContentsMargins(4,0,12,12);layout->setSpacing(14);
            auto *heading=label(titles[i]);auto f=heading->font();f.setPointSizeF(15);f.setWeight(QFont::DemiBold);heading->setFont(f);layout->addWidget(heading);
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
            {"eco","Eco · 에너지 효율","움직임과 효과를 절제합니다. 실제 소비전력은 기기별 측정이 필요합니다."},
            {"lite","Lite · 자원 절약","선택적 메뉴 연동과 화면 효과를 줄여 메모리를 확보합니다. 필수 기능은 유지합니다."}};
        auto *modeGrid=new QWidget;auto *grid=new QGridLayout(modeGrid);grid->setContentsMargins(0,0,0,0);grid->setSpacing(12);auto *exclusive=new QButtonGroup(this);exclusive->setExclusive(true);
        int modeIndex=0;
        for(const auto &mode:modes) {
            auto *button=new QPushButton;button->setProperty("role","mode");button->setProperty("mode",mode[0]);button->setCheckable(true);exclusive->addButton(button);
            button->setAccessibleName(mode[1]);button->setToolTip(mode[2]);button->setMinimumHeight(112);
            auto *content=new QVBoxLayout(button);content->setContentsMargins(16,12,16,12);content->setSpacing(6);
            auto *name=label(mode[1]);auto font=name->font();font.setWeight(QFont::DemiBold);font.setPointSizeF(11.5);name->setFont(font);
            auto *description=label(mode[2]);for(auto *text:{name,description})text->setAttribute(Qt::WA_TransparentForMouseEvents);
            content->addWidget(name);content->addWidget(description);content->addStretch();
            auto *states=new QWidget;states->setMinimumHeight(20);auto *stateRow=new QHBoxLayout(states);stateRow->setContentsMargins(0,0,0,0);stateRow->setSpacing(6);
            for(const auto &state:QList<QPair<QString,QString>>{{"currentState","✓ 사용 중"},{"recommendedState","기기 추천"}}) {
                auto *badge=new QLabel(state.second);badge->setObjectName(state.first);badge->setProperty("role","modeBadge");badge->setAttribute(Qt::WA_TransparentForMouseEvents);badge->hide();stateRow->addWidget(badge);
            }
            stateRow->addStretch();states->setAttribute(Qt::WA_TransparentForMouseEvents);content->addWidget(states);
            button->setEnabled(false);profileButtons.append(button);grid->addWidget(button,modeIndex/2,modeIndex%2);++modeIndex;
            connect(button,&QPushButton::clicked,this,[this,mode]{
                if(currentProfile==mode[0])return;
                for(auto *button:profileButtons)button->setEnabled(false);
                asyncCommand("kokage-profile",{"set",mode[0]},[this](bool ok,QString output){
                    const auto data=QJsonDocument::fromJson(output.toUtf8()).object();
                    message->setText(ok?data["message"].toString():data["error"].toString("모드를 적용할 수 없습니다."));
                    refresh("profiles");
                });
            });
        }
        // Selection cards precede the compact hardware summary, at every scale.
        layouts["profiles"]->insertWidget(1,modeGrid);
        restoreProfile=new QPushButton("변경 전 화면 효과 설정 복원");restoreProfile->setEnabled(false);
        layouts["profiles"]->addWidget(restoreProfile);
        connect(restoreProfile,&QPushButton::clicked,this,[this]{
            if(QMessageBox::question(this,"설정 복원","저장된 화면 효과와 선택 기능으로 돌아갑니다. 적용 후 다른 앱에서 바꾼 설정은 덮어쓰지 않습니다. 계속할까요?")!=QMessageBox::Yes)return;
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
        action(layouts["storage"],"파일 탐색기에서 장치 관리","kokage-files",{"computer:///"});
        action(layouts["updates"],"소프트웨어 설치 · 보안 업데이트","synaptic-pkexec");
        layouts["updates"]->addWidget(label("공식 Debian Stable / 보안 저장소를 사용합니다. 패키지 목록을 새로 고친 뒤 변경 내역을 확인해 적용하세요. 관리자 인증은 Polkit가 처리합니다. 설치·제거 중에는 전원을 끄지 마세요.\n\n복구: 부팅 메뉴의 고급 옵션에서 이전 커널이나 복구 모드를 선택할 수 있습니다. 중요한 파일을 먼저 백업하고, 복구·재설치 전 대상 디스크를 확인하세요. 이 Preview의 Secure Boot 및 기기별 호환성은 별도 확인이 필요합니다."));
        const QList<QStringList> apps={{"파일","kokage-files"},{"문서 · KWrite","kokage-notes"},{"사진 · LXImage-Qt","lximage-qt"},{"PDF · qpdfview","qpdfview"},{"압축 · LXQt Archiver","lxqt-archiver"},{"터미널 · QTerminal","qterminal"},{"웹 · Firefox ESR","firefox-esr"},{"계산기 · Qalculate!","qalculate-qt"},{"화면 캡처 · ScreenGrab","screengrab"}};
        for(const auto &a:apps)action(layouts["apps"],a[0],a[1]);
        action(layouts["apps"],"동영상 · mpv","mpv",{"--player-operation-mode=pseudo-gui"});
        for(auto *layout:layouts)layout->addStretch();
        message=new QLabel;message->setTextFormat(Qt::PlainText);message->setWordWrap(true);statusBar()->addWidget(message,1);
        connect(nav,&QListWidget::currentRowChanged,this,[this](int row){if(row>=0){pages->setCurrentIndex(row);refresh(ids[row]);}});
        nav->setCurrentRow(qMax(0,ids.indexOf(initial)));
        appearance();
    }
    ~Control() override {for(auto *p:findChildren<QProcess *>()){p->blockSignals(true);p->kill();p->waitForFinished(1000);}}
};

int main(int argc,char **argv) {
    QApplication app(argc,argv);app.setApplicationName("kokage-control");app.setOrganizationName("Kokage");
    QCommandLineParser parser;parser.addHelpOption();parser.addOption({"page","처음 열 설정 페이지","page","system"});parser.process(app);
    Control window(parser.value("page"));window.show();return app.exec();
}
