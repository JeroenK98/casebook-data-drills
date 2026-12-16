---
file: messages/
title: Chat exports from four phones
group: Telecom
---
Exports of the chat apps on four seized phones, April to early June 2026. Two apps, two formats.

**Kwik** (`device_01_kwik.txt`, `device_03_kwik.txt`) exports plain text. Each chat starts with a line `===== Chat: <name> =====`; each message is one line:

```
[dd-mm-yyyy, HH:MM:SS] Sender: message
```

The phone's owner appears as `Ik` ("me"). Deleted messages show as `Dit bericht is verwijderd`, media as `<Media weggelaten>`, forwarded messages start with `[Doorgestuurd]`. Times are the **device clock** at the time of export.

**Relay** (`device_02_relay.json`, `device_04_relay.json`) exports JSON with three parts: `export` (app, version, owner number, export time), `chats` (id, title, participants with numbers where known), and `messages`:

| field | meaning |
| --- | --- |
| id | Message id |
| chat_id | Chat |
| sender | `owner` or the contact name |
| timestamp_ms | Unix time in milliseconds (UTC) |
| type | `text`, `image` or `deleted` |
| body | Text; `null` if deleted |
| forwarded | Present and `true` if forwarded |

**device_contacts.csv** lists the contact names with the numbers stored for them on each device. Contact names are what the owner typed, often nicknames.

Messages are mostly in Dutch, with slang and some English.
