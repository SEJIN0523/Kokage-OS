/* CI-only GTK3 appearance probe. Never installed in the production filesystem. */
#include <gtk/gtk.h>
#include <stdio.h>

static gboolean finish(gpointer unused) {
    (void)unused;
    gtk_main_quit();
    return G_SOURCE_REMOVE;
}

int main(int argc, char **argv) {
    gtk_init(&argc, &argv);
    GtkWidget *window = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    gtk_window_set_title(GTK_WINDOW(window), "Kokage GTK appearance verification");
    gtk_window_set_default_size(GTK_WINDOW(window), 480, 260);
    gtk_window_set_position(GTK_WINDOW(window), GTK_WIN_POS_CENTER);
    GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 16);
    gtk_container_set_border_width(GTK_CONTAINER(box), 24);
    gtk_container_add(GTK_CONTAINER(window), box);
    gtk_box_pack_start(GTK_BOX(box), gtk_label_new("한국어 가독성 · Azure GTK"), FALSE, FALSE, 0);
    GtkWidget *entry = gtk_entry_new();
    gtk_entry_set_text(GTK_ENTRY(entry), "Kokage Azure · 한글 표시");
    gtk_box_pack_start(GTK_BOX(box), entry, FALSE, FALSE, 0);
    GtkWidget *button = gtk_button_new_with_label("설정 확인");
    gtk_box_pack_start(GTK_BOX(box), button, FALSE, FALSE, 0);
    gtk_widget_show_all(window);
    while (gtk_events_pending()) gtk_main_iteration();
    GdkRGBA color;
    gtk_style_context_get_background_color(gtk_widget_get_style_context(window), GTK_STATE_FLAG_NORMAL, &color);
    gchar *theme = NULL;
    g_object_get(gtk_settings_get_default(), "gtk-theme-name", &theme, NULL);
    GError *svg_error = NULL;
    GdkPixbuf *logo = gdk_pixbuf_new_from_file("/usr/share/kokage/azure/logo.svg", &svg_error);
    FILE *result = fopen("/run/kokage-ci/gtk-result.json", "w");
    if (!result) return 1;
    fprintf(result, "{\"theme\":\"%s\",\"window_color\":[%.6f,%.6f,%.6f,%.6f],\"scale\":%d,\"logo_rendered\":%s}",
            theme ? theme : "unknown", color.red, color.green, color.blue, color.alpha,
            gtk_widget_get_scale_factor(window), logo ? "true" : "false");
    if (logo) g_object_unref(logo);
    if (svg_error) g_error_free(svg_error);
    fclose(result);
    g_free(theme);
    FILE *ready = fopen("/run/kokage-ci/gtk-ready", "w");
    if (!ready) return 1;
    fputs("ready\n", ready);
    fclose(ready);
    g_timeout_add(8000, finish, NULL);
    gtk_main();
    gtk_widget_destroy(window);
    return 0;
}
