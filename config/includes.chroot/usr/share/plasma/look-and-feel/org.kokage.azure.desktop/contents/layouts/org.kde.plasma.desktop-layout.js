// Original Kokage layout using Plasma's standard scripting API.
// Only used for new layouts; theme switches preserve user panels.
var top = new Panel;
top.location = "top";
top.height = 32;
top.floating = false;
top.lengthMode = "fill";
top.addWidget("org.kde.plasma.pager");
top.addWidget("org.kde.plasma.panelspacer");
top.addWidget("org.kde.plasma.systemtray");
var clock = top.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", false);
clock.writeConfig("use24hFormat", 2);
var dock = new Panel;
dock.location = "bottom";
dock.height = 56;
dock.floating = true;
dock.alignment = "center";
dock.lengthMode = "fit";
var menu = dock.addWidget("org.kde.plasma.kickoff");
menu.globalShortcut = "Alt+F1";
menu.currentConfigGroup = ["General"];
menu.writeConfig("icon", "/usr/share/kokage/azure/logo.svg");
menu.writeConfig("favorites", ["kokage-files.desktop","firefox-esr.desktop","kokage-control.desktop","kokage-notes.desktop","qterminal.desktop"]);
var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", ["applications:kokage-files.desktop","applications:firefox-esr.desktop","applications:qterminal.desktop","applications:kokage-control.desktop"]);
var palette = new ConfigFile("kdeglobals", "General");
var variant = palette.readEntry("ColorScheme") === "KokageAzureLight" ? "light" : "dark";
desktopsForActivity(currentActivity()).forEach(function(d) {
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper","org.kde.image","General"];
    d.writeConfig("Image", "file:///usr/share/backgrounds/kokage-azure/azure-" + variant + ".png");
});
