# Intel MacBook low-heat profile

Kokage applies this profile only when DMI identifies an Apple MacBook and Intel P-state turbo control is available. Other computers are left untouched.

The default profile disables Intel Turbo Boost and caps max_perf_pct at 55 where that kernel interface exists. The cap reduces CPU heat further; office responsiveness may be lower. The setting is reapplied at boot and after suspend/resume.

Use sudo kokage-thermal status to inspect the detected state. Use sudo kokage-thermal balanced to restore turbo and the 100% CPU cap, or sudo kokage-thermal low-heat to re-enable the cooler profile. The setting is persistent across reboot.

The profile does not change fan curves, GPU power, browser codecs, or firmware settings. Fan behavior and CPU temperatures require validation on the actual MacBook. If Intel P-state controls are unavailable, the helper reports that it cannot apply the profile and makes no changes.

A lower CPU cap can reduce power while the CPU is active. Battery-life gains are workload and battery-health dependent; Kokage does not claim a fixed percentage. Use the same brightness, network, workload, and battery condition to compare discharge before and after.

Kokage currently does not include a browser in its desktop package set. Browser codec restrictions therefore remain out of scope until the browser package and hardware decode path are selected and tested. On older Intel graphics, supported hardware decode varies by codec; prefer hardware acceleration for supported formats before blocking codecs.