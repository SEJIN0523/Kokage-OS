#pragma once
#include "tokens.h"
#include <QListWidget>

class QLabel;

namespace KokageUi {
QLabel *label(const QString &text, QWidget *parent = nullptr);
void setTextRole(QWidget &widget, Tokens::TextRole role);
QFrame *card(const QString &title, const QString &value, const QString &icon = {});
void applyAppearance(QWidget &root);

class Sidebar final : public QListWidget {
public:
    explicit Sidebar(QWidget *parent = nullptr);
    void addPage(const QString &title, const QString &description, const QIcon &icon);
    void setCompact(bool compact);
};
}
