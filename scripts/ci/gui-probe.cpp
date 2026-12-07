// CI fixture only: compiled in the Debian builder, never installed in the OS.
#include <QApplication>
#include <QFile>
#include <QFont>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLabel>
#include <QLineEdit>
#include <QRawFont>
#include <QTimer>
#include <QStyle>
#include <QIcon>
#include <QImageReader>
#include <QPalette>
#include <QVBoxLayout>
#include <unistd.h>

int main(int argc, char **argv) {
    QApplication app(argc, argv);
    QWidget window;
    window.setWindowTitle("Kokage CI input verification");
    window.resize(520, 180);
    auto *layout = new QVBoxLayout(&window);
    QFont font = QApplication::font();
    font.setPointSizeF(11);
    auto *label = new QLabel(QString::fromUtf8("한국어 표시 및 Fcitx5 입력 검증"));
    label->setFont(font);
    auto *edit = new QLineEdit;
    edit->setFont(font);
    layout->addWidget(label);
    layout->addWidget(edit);
    window.show();
    window.raise();
    window.activateWindow();
    edit->setFocus();
    QTimer::singleShot(2000, [&]() {
        QFile ready("/run/kokage-ci/input-ready");
        ready.open(QIODevice::WriteOnly);
        ready.write("ready\n");
    });
    QObject::connect(edit, &QLineEdit::returnPressed, [&]() {
        QJsonObject data{{"input_matches", edit->text().trimmed() == QString::fromUtf8("한글")},
                         {"text", edit->text().trimmed()},
                         {"font_korean", QRawFont::fromFont(font).supportsCharacter(0xD55C)},
                         {"font_family", QRawFont::fromFont(font).familyName()},
                         {"uid", int(getuid())},
                         {"lang", QString::fromLocal8Bit(qgetenv("LANG"))},
                         {"qt_im_module", QString::fromLocal8Bit(qgetenv("QT_IM_MODULE"))},
                         {"desktop", QString::fromLocal8Bit(qgetenv("XDG_CURRENT_DESKTOP"))},
                         {"window_color", window.palette().color(QPalette::Window).name()},
                         {"text_color", window.palette().color(QPalette::WindowText).name()},
                         {"qt_style", app.style()->objectName()},
                         {"svg_supported", QImageReader::supportedImageFormats().contains("svg")},
                         {"logo_rendered", !QIcon("/usr/share/kokage/azure/logo.svg").pixmap(32,32).isNull()},
                         {"icon_theme", QIcon::themeName()},
                         {"folder_rendered", !QIcon::fromTheme("folder").pixmap(48,48).isNull()},
                         {"pdf_rendered", !QIcon::fromTheme("application-pdf").pixmap(48,48).isNull()},
                         {"scale", window.devicePixelRatioF()}};
        QFile out("/run/kokage-ci/input-result.json");
        out.open(QIODevice::WriteOnly);
        out.write(QJsonDocument(data).toJson(QJsonDocument::Compact));
        out.close();
        QTimer::singleShot(1500, &app, &QApplication::quit);
    });
    return app.exec();
}
