#pragma once
#include <QString>
class QFrame;
class QLabel;
class QWidget;

namespace KokageUi {
QLabel *label(const QString &text, QWidget *parent = nullptr);
QFrame *card(const QString &title, const QString &value, const QString &icon = {});
void applyAppearance(QWidget &root);
}
