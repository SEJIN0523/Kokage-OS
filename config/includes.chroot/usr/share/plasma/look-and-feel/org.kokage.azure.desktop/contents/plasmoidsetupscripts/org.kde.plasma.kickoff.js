// Standard new-applet presentation hook. Initial favorites are supplied via
// upstream kicker-extra-favoritesrc before KActivities imports them, avoiding
// a race with QML model initialization. Existing user favorites remain intact.
applet.currentConfigGroup = ["General"];
applet.writeConfig("favoritesDisplay", 1);
applet.writeConfig("compactMode", true);
applet.writeConfig("appNameFormat", 0);
applet.writeConfig("systemApplications", ["kokage-files.desktop", "kokage-control.desktop"]);
