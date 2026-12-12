// CI-only rendered-surface oracle. No production inclusion or polling.
#pragma once
#include <QWidget>
#include <QImage>
#include <QJsonObject>
#include <QJsonArray>
#include <QPalette>
#include <QPoint>
#include <QColor>
#include <cmath>
namespace SurfaceCheck {
inline QJsonArray rect(const QRect &r) { return {r.x(),r.y(),r.width(),r.height()}; }
inline QJsonObject palette(const QPalette &p) {
    QJsonObject out;
    for (auto g:{QPalette::Active,QPalette::Inactive,QPalette::Disabled}) {
        QJsonObject roles;
        for (auto role:{QPalette::Window,QPalette::Base,QPalette::AlternateBase,QPalette::Text,QPalette::WindowText,QPalette::Button,QPalette::ButtonText,QPalette::Highlight,QPalette::HighlightedText,QPalette::Mid,QPalette::ToolTipBase,QPalette::ToolTipText})
            roles[QString::number(int(role))]=p.color(g,role).name();
        out[QString::number(int(g))]=roles;
    }
    return out;
}
inline QJsonObject sample(QWidget *w, QPoint point, QColor expected) {
    const auto image=w->grab().toImage().convertToFormat(QImage::Format_RGB32);
    const qreal dpr=w->devicePixelRatioF();
    const QPoint center(qRound(point.x()*dpr),qRound(point.y()*dpr));
    QJsonArray samples; int count=0, matched=0;
    // 5x5 physical pixels from a known flat interior; tolerance 4/255/channel.
    for(int dy=-2;dy<=2;++dy)for(int dx=-2;dx<=2;++dx) {
        QPoint at=center+QPoint(dx,dy);
        if(!image.rect().contains(at))continue;
        const QColor got=image.pixelColor(at);++count;
        if(qAbs(got.red()-expected.red())<=4 && qAbs(got.green()-expected.green())<=4 && qAbs(got.blue()-expected.blue())<=4)++matched;
        if(dx==0 && dy==0)samples.append(got.name());
    }
    return {{"class",w->metaObject()->className()},{"object",w->objectName()},
        {"geometry",rect(w->geometry())},{"dpr",dpr},{"png_size",QJsonArray{image.width(),image.height()}},
        {"roi_center_logical",QJsonArray{point.x(),point.y()}},{"roi_center_px",QJsonArray{center.x(),center.y()}},
        {"expected",expected.name()},{"actual_center",samples},{"samples",count},{"matched",matched},
        {"pass",count==25 && matched>=24},{"palette",palette(w->palette())}};
}
inline QJsonObject ink(QWidget *w,QRect area,QColor background,QColor foreground) {
    const auto image=w->grab().toImage().convertToFormat(QImage::Format_RGB32);
    const qreal dpr=w->devicePixelRatioF();
    area=area.intersected(w->rect());
    const QRect physical(qRound(area.x()*dpr),qRound(area.y()*dpr),qRound(area.width()*dpr),qRound(area.height()*dpr));
    int matched=0;
    for(int y=physical.top();y<=physical.bottom();++y)for(int x=physical.left();x<=physical.right();++x) {
        if(!image.rect().contains(x,y))continue;
        const auto pixel=image.pixelColor(x,y);
        // Allow font antialiasing (32/255), not arbitrary foreground colours.
        if(qAbs(pixel.red()-foreground.red())<=32 && qAbs(pixel.green()-foreground.green())<=32 && qAbs(pixel.blue()-foreground.blue())<=32)++matched;
    }
    const auto luminance=[](QColor color){
        const auto linear=[](double v){v/=255.;return v<=.04045?v/12.92:std::pow((v+.055)/1.055,2.4);};
        return .2126*linear(color.red())+.7152*linear(color.green())+.0722*linear(color.blue());
    };
    const double a=luminance(background),b=luminance(foreground);
    const double contrast=(qMax(a,b)+.05)/(qMin(a,b)+.05);
    return {{"region_logical",rect(area)},{"region_px",rect(physical)},{"dpr",dpr},
        {"expected_text",foreground.name()},{"expected_background",background.name()},
        {"matching_ink_pixels",matched},{"expected_contrast",contrast},{"pass",matched>=8 && contrast>=4.5}};
}

}
