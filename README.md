# Refract for Kodi

A Kodi service add-on (`service.refract`) that marks what you watch in Kodi as watched on
[Refract](https://getrefract.app): when an episode or a movie ends, your progress, diary and stats
update without a tap.

## Status

Version 0.1.4. In Kodi's official add-on repository since 0.1.2: in Kodi, Settings › Add-ons ›
Install from repository › Kodi Add-on repository › Services › Refract. Kodi then updates it by itself
once a new version is accepted there ([xbmc/repo-scripts](https://github.com/xbmc/repo-scripts), branch
`matrix`).

A version not accepted there yet installs from the zip of the
[latest release](https://github.com/refracters/refract-kodi/releases/latest): download the zip, copy it
where Kodi can read it (the device's storage, a USB stick, a network share), then Settings › Add-ons ›
Install from zip file. A GitHub page added as a source in Kodi's file manager shows nothing: Kodi only
browses folders that list their files.

## What it does

- **Connect once** from the add-on settings: Kodi shows a short code, you approve it on
  getrefract.app/device from your phone or computer (OAuth 2.0 device authorization grant).
  The add-on is a public client and holds no secret.
- **Marks finished plays only.** A play counts once its furthest position passes the threshold
  (90 % by default); a partial play writes nothing. Movies are logged with an `Idempotency-Key`, so a
  retry never logs a play twice.
- **Matches by ids, never by title.** An episode of the library by its own TMDB, TheTVDB or IMDb id when
  Refract finds it on the show Kodi plays, else by its show's id with Kodi's season and episode numbers
  (TheTVDB numbering when the library was scraped from TheTVDB). An episode played outside the library
  (an add-on playing from a Trakt or TMDB list), for which Kodi knows no show: by its own id when Refract
  finds it with Kodi's season and number, else by the same id read as its show's, kept only when that
  show's title is the one Kodi shows (such add-ons often give an episode its show's id; the title
  confirms an id, it never finds a title). A movie by its TMDB or IMDb id. Items without ids (most
  streams) are skipped.

## Tests

```sh
python3 -m unittest discover tests
```

Settings: mark episodes, mark movies, threshold, notification.

## Install for testing

```sh
./build.sh
```

Then in Kodi: Settings › Add-ons › Install from zip file › `dist/service.refract-<version>.zip`.

## Requirements

Kodi 19 (Matrix) or later. Standard library only: no dependency from the Kodi repository.

## Licence

GPL-2.0-or-later, see [LICENSE](LICENSE).
