+++
title = "Which Jenkins LTS lines can go straight to 2.580.3"
description = "We started Jenkins 328 times: every LTS line from 2.60.3 to 2.568.3, with the 100 and the 300 most installed plugins, upgraded to 2.580.3 by replacing only the core and in steps. From 2.440.3 a core-only upgrade loaded every plugin. From 2.346.3 or older it never did, because 2.580.3 no longer ships the plugins that were split out of core."
path = "jenkins/upgrade-matrix"
template = "matrix.html"

[extra]
matrix_data = "static/jenkins/upgrade-matrix/2.580.3/matrix.json"
og_image = "/assets/social-preview-jenkins-upgrade.png"
subtitle = "Rehearsed 2026-11-30, recounted 2026-12-22 · 38 LTS lines · 100 and 300 plugins · 328 Jenkins starts"
+++

**Short answer.** If your controller is on 2.440.3 or newer, replacing only the war, the
package or the image with 2.580.3 loaded all of the 300 most installed plugins. From 2.361.4 to
2.426.3 Jenkins started and no plugin failed, but a few lost features, and with them saved
settings. On 2.346.3 or
older it never worked: plugins failed or loaded only partly, and with 300
plugins 12 of those 21 lines did not start at all. Going in steps, through 2.346.3, 2.462.3 and 2.541.3 and
changing Java on the way, loaded every plugin from every line. 2.580.3 needs Java 21, on the
controller and on the agents.

**Replace the plugins before you start the new core, not after.** A plugin that loads can still
fail once it is used. If you log in through LDAP and come from 2.462.3 or older, nobody can log
in after a core-only upgrade. If you come from 2.426.3 or older, the first start can drop
settings of the Docker plugin for good. [Details below](#plugins-first).

<!-- matrix-strip -->

**Recounted on 2026-12-22.** Our tool missed one way in which a plugin loads partly: Jenkins
finds the extension but cannot create it, and skips it. We counted again from the logs of the
same run, this time with those. 35 of the 76 rows now show more plugins loading partly, and 2.401.3,
2.414.3 and 2.426.3 with 300 plugins no longer count as "all load". No other result changed:
the same lines start, the same plugins fail, and every stepped path still ends with every
plugin loaded.

**New in 2.580.3.** It came out on 2026-11-25 with dependency updates only; the
[changelog](https://www.jenkins.io/changelog-stable/#v2.580.3) lists no security fix for core.
The same day's [plugin advisory](https://www.jenkins.io/security/advisory/2026-11-25/) matters
more: it fixes sandbox bypasses in Pipeline: Groovy and Script Security, rated high, so update
plugins after you replace the core. We ran the whole table again on 2026-11-30 and every one of
the 76 rows came out the same as for 2.580.2. The only difference: with 300 plugins, the paths
from 2.401.3 on end with one more plugin, `nimbus-jose-jwt-api`, which newer plugin releases
pull in. The plan for each row now also lists deprecated plugins: 33 of the 319 plugins on the
2.568.3 path are marked deprecated, 19 of them Blue Ocean plugins. They still load on 2.580.3.
If you are already on 2.580.2, replacing the core and updating plugins is enough.
Earlier tables are kept for reference: [2.580.2](/jenkins/upgrade-matrix/2.580.2/) and
[2.580.1](/jenkins/upgrade-matrix/2.580.1/).

**Since 2.580.1.** Jenkins
[2.574](https://www.jenkins.io/changelog/#v2.574) and
[2.577](https://www.jenkins.io/changelog/#v2.577) took the plugins that were split out of
core out of the war. Before, an upgraded controller installed the ones it was missing from
its own war. Jenkins does not download them when it starts, so a controller older than 2.356
comes up on 2.580.3 without `instance-identity`, and older ones also without `sshd` and the
JavaMail plugins. This happens even when the update center is reachable: we repeated the
upgrade to 2.580.1 from 2.346.3 and 2.277.4 with network access and got the same failure. If yours is on
2.356 or older, upgrade to an LTS that still bundles them (2.568.3 or earlier) first, update
your plugins there, and only then go to 2.580.3. Copying in `instance-identity` alone is not
enough: it needs a newer `bouncycastle-api` too.

## How we tested

- **Starting points:** the last release of every LTS line from 2.60.3 (the oldest
  `jenkins/jenkins` image) to 2.568.3, 38 lines.
- **Plugins:** for each line, the 100 and the 300 plugins most installed on it in the Jenkins
  usage statistics (March 2026, 234,780 controllers), each at the newest release that line
  could load. The 38 lines cover 79.1% of those controllers.
- **Rehearsals:** every controller was started without network in the official image three
  ways: as it is, with only the core replaced by 2.580.3, and at every stop of the stepped
  path with the plugin versions for that stop. The upgrades start Jenkins as an upgrade from
  the previous version, not as a new install. A plugin counts as failing when Jenkins does not
  load it, and as loading partly when some of its extensions fail to load.

## What we found

- **Replacing only the core, 300 plugins:** Jenkins did not start from 12 lines and started
  with plugins failing or loading partly from 15 more. 18.3% of the reporting controllers are
  on those lines. With 100 plugins it always started, but on 21 lines (10.8% of controllers)
  plugins failed or loaded partly.
- **Why:** the logs show Jenkins failing to find classes from the plugins that used to come
  with the war, for example `InstanceIdentity` upgrading from 2.346.3 and the `sshd` module's
  `SshCommandFactory` from 2.277.4. Then Jenkins cannot inject the extensions that need them
  and stops. Which extension stops it varies between runs: Bitbucket Server Integration,
  Kubernetes Credentials Provider or Git.
- **2.361.4 to 2.426.3: tool installers.** 2.580.3 no longer ships the commons-compress library
  in core. With 300 plugins, the versions these lines had of `nodejs` and `docker-plugin`, and
  up to 2.414.3 of `dependency-check-jenkins-plugin`, still need it. Jenkins loads them but
  drops the automatic installers of NodeJS and Dependency-Check and the SSH connector of the
  Docker plugin. [What that does to your settings](#plugins-first).
- **2.89.4 to 2.176.4: an old `trilead-api`.** About 120 of 305 plugins failed after a
  core-only upgrade from 2.89.4 to 2.150.3, and 2.164.3 and 2.176.4 did not start. Every
  dependency cycle in those logs runs through `trilead-api`. Controllers on these lines have
  1.0.1 or 1.0.3, older than 1.0.4, the version it had when it was split out of core. Jenkins
  then adds dependencies from it to `jaxb` and `jdk-tool`, which depend back on it, and turns
  off every plugin in the cycle. One of them is `script-security`, and most of the others
  need it. Before 2.577, the war replaced the old `trilead-api`.
- **Three files get Jenkins to start, but some plugins stay broken.** Before you start the new
  core, copy these into `$JENKINS_HOME/plugins`: `instance-identity`, a newer
  `bouncycastle-api`, and on 2.176.4 or older also `trilead-api` 1.0.4 (the old core cannot
  install it, it needs 2.184). On 2026-12-22 we tried this on 2.580.3 with the 300-plugin list
  of each of the 21 lines from 2.60.3 to 2.346.3. From 19 of them Jenkins started and no plugin
  failed; 2.289.3 and 2.303.3 kept the failures they had before the upgrade. But 2 to 10
  plugins per line loaded only partly. From 2.249.3 or older, that includes the settings of
  `mailer` and `email-ext`, which need the JavaMail plugins. Until 2026-12-22 this page said
  that all plugins loaded with these files. That was wrong: we had not counted the plugins that
  load partly.
- **More files help only a little.** With `javax-mail-api`, `javax-activation-api` and `sshd`
  3.236.ved5e1b_cb_50b_2 as well, `mailer` and `email-ext` loaded fully, but 2 to 7 plugins still loaded
  partly, `ssh-agent` among them from 2.319.3 or older. Do not copy in the newest `sshd`: with
  it, 5 to 207 plugins failed, because older plugins end up in a new dependency cycle.
- **If you log in through LDAP, these files are not enough.** With LDAP login set up on the
  2.176.4 list, Jenkins did not start even with all six files. From 2.263.4 to 2.346.3 it
  started, but nobody could log in. Go in steps.
- **In steps:** with the plugin versions for each stop, plus the split-out plugins each stop
  needs, every line reached 2.580.3 with every plugin loaded, with 100 and with 300 plugins.
- **The Java for a stop is not always the one you would pick.** At the 2.346.3 stop the gradle
  plugin needs Java 11, not Java 8. The update center does not publish plugins' minimum Java;
  only the plugin's own manifest has it.

## Why plugins come first {#plugins-first}

The table says whether plugins load. On 2026-12-29 we also set some of them up, with small
plugin sets in the versions of each line, and then started 2.580.3 on the same `JENKINS_HOME`.

- **LDAP login, from 2.462.3 or older: nobody can log in.** We logged in through a test LDAP
  server. On 2.426.3 and 2.462.3 that worked. After a core-only upgrade to 2.580.3, the right
  password gave an error page from each of the ten lines we tried between 2.263.4 and 2.462.3
  (from 2.346.3 or older with the extra files above, so that Jenkins starts). From 2.479.3 or newer it worked. Upgrading only as far as 2.479.3 breaks it too: the
  [upgrade guide for 2.479](https://www.jenkins.io/doc/upgrade-guide/2.479/) says to upgrade the
  LDAP plugin together with core. With the current `ldap` and the plugins it needs copied in
  before the first start, login worked from 2.346.3, 2.426.3 and 2.462.3.
- **Docker agents that connect over SSH, from 2.361.4 to 2.426.3: the setting is lost.** On the
  first start Jenkins could not read the SSH connector of a Docker agent template, used the
  inbound (JNLP) connector instead and saved that to `config.xml`. Nobody had pressed Save, and
  *Manage Old Data* did not list it. Updating the plugins afterwards did not bring the setting
  back; you need a backup of `config.xml`, or have to set it again.
- **NodeJS and Dependency-Check installers: at risk until you update.** Jenkins came up without
  the installer, and a NodeJS job failed with "Couldn't find any executable", even though
  Node.js was already installed. For NodeJS we also checked what comes back: the setting was
  still on disk and worked again after the plugin update, but once the tool settings were saved
  before the update, it was gone. `nodejs` is affected from 2.361.4 to 2.426.3,
  `dependency-check-jenkins-plugin` to 2.414.3.
- **With the plugins replaced first, nothing was lost.** We stopped Jenkins on 2.426.3, put the
  plugin versions for 2.580.3 into `$JENKINS_HOME/plugins` and only then started 2.580.3. All
  three settings were still there and the NodeJS job passed.

The Docker, NodeJS and Dependency-Check problems share one cause: commons-compress left core in
[2.489](https://www.jenkins.io/changelog/2.489/), so 2.492.1 was the first LTS without it. Many
new plugin versions do not install on the old core, which is why the files have to be copied
while Jenkins is stopped. Back up `JENKINS_HOME` first.

## 300 most installed plugins

| From | Controllers | Before the upgrade | Core only → 2.580.3 | Steps | After the steps |
|---|---|---|---|---|---|
| 2.60.3 | <0.1% | ✅ all load | ⚠️ 11 load partly | 2.346.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.73.3 | <0.1% | ✅ all load | ⚠️ 12 load partly | 2.346.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.89.4 | <0.1% | ✅ all load | ⚠️ **121 fail**, 14 load partly | 2.346.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.107.3 | <0.1% | ✅ all load | ⚠️ **121 fail**, 14 load partly | 2.346.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.121.3 | 0.1% | ⚠️ 1 load partly | ⚠️ **122 fail**, 13 load partly | 2.346.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.138.4 | 0.2% | ✅ all load | ⚠️ **126 fail**, 10 load partly | 2.346.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.150.3 | 0.2% | ✅ all load | ⚠️ **127 fail**, 10 load partly | 2.346.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.164.3 | 0.3% | ✅ all load | ❌ does not start (**1 fail**, 10 load partly) | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.176.4 | 0.4% | ✅ all load | ❌ does not start (**1 fail**, 9 load partly) | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.190.3 | 0.4% | ✅ all load | ❌ does not start (8 load partly) | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.204.6 | 0.4% | ✅ all load | ❌ does not start (8 load partly) | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.222.4 | 0.5% | ✅ all load | ❌ does not start (8 load partly) | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.235.5 | 0.5% | ✅ all load | ❌ does not start (7 load partly) | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.249.3 | 0.5% | ✅ all load | ❌ does not start (7 load partly) | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.263.4 | 0.7% | ✅ all load | ❌ does not start (4 load partly) | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.277.4 | 0.5% | ✅ all load | ❌ does not start (4 load partly) | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.289.3 | 0.7% | ⚠️ **97 fail** | ⚠️ **97 fail**, 3 load partly | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.303.3 | 0.7% | ⚠️ **98 fail** | ⚠️ **98 fail**, 3 load partly | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.319.3 | 0.9% | ✅ all load | ❌ does not start (2 load partly) | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.332.4 | 1.4% | ✅ all load | ❌ does not start (2 load partly) | 2.462.3 (Java 11) → 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.346.3 | 2.2% | ⚠️ 1 load partly | ❌ does not start (2 load partly) | 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.361.4 | 0.7% | ⚠️ 1 load partly | ⚠️ 5 load partly | 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.375.4 | 0.8% | ⚠️ 1 load partly | ⚠️ 5 load partly | 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.387.3 | 1.3% | ⚠️ 1 load partly | ⚠️ 5 load partly | 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.401.3 | 1.0% | ✅ all load | ⚠️ 3 load partly | 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.414.3 | 1.2% | ✅ all load | ⚠️ 3 load partly | 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.426.3 | 2.6% | ✅ all load | ⚠️ 2 load partly | 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.440.3 | 2.1% | ✅ all load | ✅ all load | 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.452.4 | 2.2% | ✅ all load | ✅ all load | 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.462.3 | 3.7% | ✅ all load | ✅ all load | 2.541.3 (Java 17) → 2.580.3 (Java 21) | ✅ all load |
| 2.479.3 | 3.5% | ✅ all load | ✅ all load | 2.580.3 (Java 21) | ✅ all load |
| 2.492.3 | 4.2% | ✅ all load | ✅ all load | 2.580.3 (Java 21) | ✅ all load |
| 2.504.3 | 4.7% | ✅ all load | ✅ all load | 2.580.3 (Java 21) | ✅ all load |
| 2.516.3 | 5.7% | ✅ all load | ✅ all load | 2.580.3 (Java 21) | ✅ all load |
| 2.528.3 | 11.6% | ✅ all load | ✅ all load | 2.580.3 (Java 21) | ✅ all load |
| 2.541.3 | 23.2% | ✅ all load | ✅ all load | 2.580.3 (Java 21) | ✅ all load |
| 2.555.3 | – | ✅ all load | ✅ all load | 2.580.3 (Java 21) | ✅ all load |
| 2.568.3 | – | ✅ all load | ✅ all load | 2.580.3 (Java 21) | ✅ all load |

## 100 most installed plugins

From 2.361.4 on, all 100 loaded before the upgrade, after a core-only upgrade and after the
steps. The lines before it:

| From | Controllers | Before the upgrade | Core only → 2.580.3 | After the steps |
|---|---|---|---|---|
| 2.60.3 | <0.1% | ✅ all load | ⚠️ 7 load partly | ✅ all load |
| 2.73.3 | <0.1% | ✅ all load | ⚠️ 8 load partly | ✅ all load |
| 2.89.4 | <0.1% | ✅ all load | ⚠️ **42 fail**, 6 load partly | ✅ all load |
| 2.107.3 | <0.1% | ✅ all load | ⚠️ **42 fail**, 6 load partly | ✅ all load |
| 2.121.3 | 0.1% | ✅ all load | ⚠️ **44 fail**, 6 load partly | ✅ all load |
| 2.138.4 | 0.2% | ✅ all load | ⚠️ **44 fail**, 5 load partly | ✅ all load |
| 2.150.3 | 0.2% | ✅ all load | ⚠️ **45 fail**, 5 load partly | ✅ all load |
| 2.164.3 | 0.3% | ✅ all load | ⚠️ **2 fail**, 9 load partly | ✅ all load |
| 2.176.4 | 0.4% | ✅ all load | ⚠️ **2 fail**, 9 load partly | ✅ all load |
| 2.190.3 | 0.4% | ✅ all load | ⚠️ 7 load partly | ✅ all load |
| 2.204.6 | 0.4% | ✅ all load | ⚠️ 7 load partly | ✅ all load |
| 2.222.4 | 0.5% | ✅ all load | ⚠️ 7 load partly | ✅ all load |
| 2.235.5 | 0.5% | ✅ all load | ⚠️ 6 load partly | ✅ all load |
| 2.249.3 | 0.5% | ✅ all load | ⚠️ 6 load partly | ✅ all load |
| 2.263.4 | 0.7% | ✅ all load | ⚠️ 3 load partly | ✅ all load |
| 2.277.4 | 0.5% | ✅ all load | ⚠️ 3 load partly | ✅ all load |
| 2.289.3 | 0.7% | ⚠️ **30 fail** | ⚠️ **30 fail**, 1 load partly | ✅ all load |
| 2.303.3 | 0.7% | ⚠️ **31 fail** | ⚠️ **31 fail**, 1 load partly | ✅ all load |
| 2.319.3 | 0.9% | ✅ all load | ⚠️ 3 load partly | ✅ all load |
| 2.332.4 | 1.4% | ✅ all load | ⚠️ 2 load partly | ✅ all load |
| 2.346.3 | 2.2% | ✅ all load | ⚠️ 2 load partly | ✅ all load |

## What this does not cover

- The table was rehearsed without network. With network access we repeated only the upgrades
  to 2.580.1 from 2.346.3 and 2.277.4 with 300 plugins; both failed the same way.
- These are synthetic controllers: popular plugins, but no jobs, no configuration as code, no
  credentials and no agents. "All load" does not mean that a plugin works once it is set up; we
  checked that only for [the four above](#plugins-first). Your controller has pinned versions and plugins nobody else uses.
- 2.289.3 and 2.303.3 already fail before the upgrade, with about 100 plugins down on a
  dependency cycle around the credentials plugin. We have not seen that on a real controller,
  and it may come from picking the newest release of every plugin.
- Some plugins load partly before the upgrade too: `blueocean-rest-impl` from 2.361.4 to
  2.387.3, `prometheus` on 2.346.3 and `copyartifact` on 2.121.3.
- The tests with extra files used the plugin lists only, on Java 21 without a container. Run
  the same way without extra files, all 21 lines gave the same counts as the table.
- Usage shares are from March 2026, so 2.555.3 and 2.568.3 show none.

## Use the data

The rows behind both tables are published as JSON:
[matrix.json](/jenkins/upgrade-matrix/2.580.3/matrix.json),
one row per starting line and plugin count (76 rows). Every table since 2.580.1, with the plan and
summary for each row, is also on the
[matrix branch](https://github.com/keelinfra/jenkins-upgrade/tree/matrix), with the counts from
before 2026-12-22. Each row has the starting `core`, the
result of replacing only the core (`asIs`), and the `stops` of the tested path in order, each
with its `core` and the `java` it ran on.

If an AI agent is upgrading your controller, give it that file. Ask it to take the row for your
LTS line and to go through its `stops` in order: switch the controller and every agent to the
stop's `java`, stop Jenkins, put the plugin versions for the stop's `core` in place, and only
then start that core. Every plugin has to be updated before going on to the next stop. Use `java`, not `planJava`: `java` is what the rehearsal needed, and it is
newer where a plugin required it: from 2.150.3 or older, the gradle plugin needs Java 11 at the
2.346.3 stop, where the plan alone says Java 8.

## Your own plugin list

Run this in *Manage Jenkins → Script Console* and send the output to
[hello@keelinfra.io](mailto:hello@keelinfra.io?subject=Jenkins%20upgrade%20rehearsal):

```groovy
Jenkins.instance.pluginManager.plugins.sort { it.shortName }.each { println "${it.shortName}:${it.version}" }
```

We run the same rehearsal with your plugins and your target version, and reply in writing:
which stops your upgrade needs, which Java each one runs on, which plugins fail at which
stop, and which split-out plugins it is missing. This is free: real plugin lists are how we
test the rehearsal.

Or run it yourself: the table was made with [jenkins-upgrade](/jenkins/upgrade/),
which plans the stops for your plugin list, rehearses each one in a container, and after the
real upgrade says whether to keep it or roll back.
