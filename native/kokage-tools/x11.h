// Minimal EWMH helpers shared by Kokage Capture and Kokage Snap (X11 only).
// Read-only queries plus one standard request (_NET_MOVERESIZE_WINDOW) that
// any pager may send; KWin applies its own rules. All rectangles are in
// physical root-window pixels.
#pragma once
#include <QGuiApplication>
#include <QtGui/qtguiglobal.h>
#include <QList>
#include <QRect>
#include <QString>
#include <xcb/xcb.h>
#include <cstdlib>
#include <cstring>
#include <vector>

namespace KokageX11 {

inline xcb_connection_t *connection() {
#if QT_CONFIG(xcb)
    auto *native = qGuiApp ? qGuiApp->nativeInterface<QNativeInterface::QX11Application>() : nullptr;
    return native ? native->connection() : nullptr;
#else
    return nullptr; // offscreen/Wayland builds: window features report "unavailable"
#endif
}

inline xcb_window_t root() {
    auto *c = connection();
    if (!c) return 0;
    return xcb_setup_roots_iterator(xcb_get_setup(c)).data->root;
}

inline xcb_atom_t atom(const char *name) {
    auto *c = connection();
    if (!c) return XCB_ATOM_NONE;
    auto *reply = xcb_intern_atom_reply(c, xcb_intern_atom(c, false, std::strlen(name), name), nullptr);
    const xcb_atom_t value = reply ? reply->atom : xcb_atom_t(XCB_ATOM_NONE);
    std::free(reply);
    return value;
}

inline std::vector<uint32_t> property32(xcb_window_t window, const char *name, xcb_atom_t type) {
    std::vector<uint32_t> values;
    auto *c = connection();
    if (!c || !window) return values;
    auto *reply = xcb_get_property_reply(c, xcb_get_property(c, false, window, atom(name), type, 0, 4096), nullptr);
    if (reply && reply->format == 32) {
        const auto *data = static_cast<const uint32_t *>(xcb_get_property_value(reply));
        values.assign(data, data + xcb_get_property_value_length(reply) / 4);
    }
    std::free(reply);
    return values;
}

inline QString title(xcb_window_t window) {
    auto *c = connection();
    if (!c) return {};
    auto *reply = xcb_get_property_reply(c, xcb_get_property(c, false, window, atom("_NET_WM_NAME"), atom("UTF8_STRING"), 0, 1024), nullptr);
    QString text;
    if (reply && reply->format == 8)
        text = QString::fromUtf8(static_cast<const char *>(xcb_get_property_value(reply)), xcb_get_property_value_length(reply));
    std::free(reply);
    return text;
}

inline xcb_window_t activeWindow() {
    const auto value = property32(root(), "_NET_ACTIVE_WINDOW", XCB_ATOM_WINDOW);
    return value.empty() ? 0 : value.front();
}

struct Extents { int left = 0, right = 0, top = 0, bottom = 0; };

inline Extents frameExtents(xcb_window_t window) {
    const auto value = property32(window, "_NET_FRAME_EXTENTS", XCB_ATOM_CARDINAL);
    Extents e;
    if (value.size() == 4) e = {int(value[0]), int(value[1]), int(value[2]), int(value[3])};
    return e;
}

// Client area in root coordinates.
inline QRect clientRect(xcb_window_t window) {
    auto *c = connection();
    if (!c || !window) return {};
    auto *geometry = xcb_get_geometry_reply(c, xcb_get_geometry(c, window), nullptr);
    if (!geometry) return {};
    auto *position = xcb_translate_coordinates_reply(c, xcb_translate_coordinates(c, window, root(), 0, 0), nullptr);
    QRect rect;
    if (position) rect = QRect(position->dst_x, position->dst_y, geometry->width, geometry->height);
    std::free(position);
    std::free(geometry);
    return rect;
}

inline QRect frameRect(xcb_window_t window) {
    const QRect client = clientRect(window);
    if (client.isEmpty()) return {};
    const auto e = frameExtents(window);
    return client.adjusted(-e.left, -e.top, e.right, e.bottom);
}

inline bool hasAtom(const std::vector<uint32_t> &values, const char *name) {
    const auto wanted = atom(name);
    for (auto value : values) if (value == wanted) return true;
    return false;
}

// Ordinary application windows (not panels, desktop, notifications, hidden).
inline bool isNormal(xcb_window_t window) {
    const auto types = property32(window, "_NET_WM_WINDOW_TYPE", XCB_ATOM_ATOM);
    for (const char *name : {"_NET_WM_WINDOW_TYPE_DOCK", "_NET_WM_WINDOW_TYPE_DESKTOP", "_NET_WM_WINDOW_TYPE_NOTIFICATION",
                             "_NET_WM_WINDOW_TYPE_SPLASH", "_NET_WM_WINDOW_TYPE_TOOLTIP"})
        if (hasAtom(types, name)) return false;
    return !hasAtom(property32(window, "_NET_WM_STATE", XCB_ATOM_ATOM), "_NET_WM_STATE_HIDDEN");
}

struct Window { xcb_window_t id; QRect frame; QString title; };

// Top-most first.
inline QList<Window> windows() {
    QList<Window> list;
    const auto stack = property32(root(), "_NET_CLIENT_LIST_STACKING", XCB_ATOM_WINDOW);
    for (auto it = stack.rbegin(); it != stack.rend(); ++it) {
        if (!isNormal(*it)) continue;
        const QRect frame = frameRect(*it);
        if (!frame.isEmpty()) list << Window{*it, frame, title(*it)};
    }
    return list;
}

// Usable area of the current desktop (excludes the taskbar).
inline QRect workArea() {
    const auto area = property32(root(), "_NET_WORKAREA", XCB_ATOM_CARDINAL);
    const auto current = property32(root(), "_NET_CURRENT_DESKTOP", XCB_ATOM_CARDINAL);
    const size_t desktop = current.empty() ? 0 : current.front();
    if (area.size() >= (desktop + 1) * 4)
        return QRect(int(area[desktop * 4]), int(area[desktop * 4 + 1]), int(area[desktop * 4 + 2]), int(area[desktop * 4 + 3]));
    return {};
}

inline void clientMessage(xcb_window_t window, const char *type, std::initializer_list<uint32_t> data) {
    auto *c = connection();
    if (!c) return;
    xcb_client_message_event_t event{};
    event.response_type = XCB_CLIENT_MESSAGE;
    event.format = 32;
    event.window = window;
    event.type = atom(type);
    int i = 0;
    for (auto value : data) event.data.data32[i++] = value;
    xcb_send_event(c, false, root(), XCB_EVENT_MASK_SUBSTRUCTURE_REDIRECT | XCB_EVENT_MASK_SUBSTRUCTURE_NOTIFY,
                   reinterpret_cast<const char *>(&event));
}

// Place a window so that its frame covers `frame` (root pixels). Leaves
// maximised/fullscreen state first; source indication 2 = pager/tool.
inline void placeFrame(xcb_window_t window, const QRect &frame) {
    auto *c = connection();
    if (!c || !window) return;
    clientMessage(window, "_NET_WM_STATE", {0, atom("_NET_WM_STATE_MAXIMIZED_VERT"), atom("_NET_WM_STATE_MAXIMIZED_HORZ"), 2, 0});
    clientMessage(window, "_NET_WM_STATE", {0, atom("_NET_WM_STATE_FULLSCREEN"), 0, 2, 0});
    const auto e = frameExtents(window);
    const uint32_t flags = 1u /* NorthWest gravity */ | (1u << 8) | (1u << 9) | (1u << 10) | (1u << 11) | (2u << 12);
    clientMessage(window, "_NET_MOVERESIZE_WINDOW",
                  {flags, uint32_t(frame.x()), uint32_t(frame.y()),
                   uint32_t(qMax(1, frame.width() - e.left - e.right)), uint32_t(qMax(1, frame.height() - e.top - e.bottom))});
    clientMessage(window, "_NET_ACTIVE_WINDOW", {2, XCB_CURRENT_TIME, 0});
    xcb_flush(c);
}

} // namespace KokageX11
