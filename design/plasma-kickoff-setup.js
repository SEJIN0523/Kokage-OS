// Plasma invokes this standard setup hook when a new applet is created,
// before Kickoff ports its initial favorites into KActivities. No daemon or
// upstream QML patch; existing user favorites are never replaced.
applet.currentConfigGroup = ["General"];
if (!applet.readConfig("favoritesPortedToKAstats", false)) {
    applet.writeConfig("favorites", ["kokage-files.desktop", "firefox-esr.desktop",
        "kokage-control.desktop", "kokage-notes.desktop", "qterminal.desktop"]);
}
applet.writeConfig("favoritesDisplay", 1);
applet.writeConfig("compactMode", true);
applet.writeConfig("appNameFormat", 0);
applet.writeConfig("systemApplications", ["kokage-files.desktop", "kokage-control.desktop"]);
