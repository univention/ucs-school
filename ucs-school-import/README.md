# HTTP-API

## Installation

### Backend (on Primary Directory Node)

```sh
univention-install ucs-school-import-http-api
```

To check that the API exists,
open `https://<dc_master>/api/v1/` with `$BROWSER`.

### UMC frontend

```sh
univention-install ucs-school-umc-import
```

### Configuration

To use the produced CSV file with the HTTP-API service,
you must use the following configuration file:

```sh
cp /usr/share/ucs-school-import/configs/user_import_http-api.json /var/lib/ucs-school-import/configs/user_import.json
# or to /var/lib/ucs-school-import/configs/<OU>.json
```

If you already have the `/var/lib/ucs-school-import/configs/user_import.json` file,
you must adapt it to provide a `school` field.

### Test data

To create test data, run the following command:

```sh
/usr/share/ucs-school-import/scripts/ucs-school-testuser-import \
--httpapi \
--teachers 10 \
--classes 3 \
--create-email-addresses \
--verbose \
<existing OU>
```

The script creates a file with a name similar to `test_users_2017-09-07_16:09:46.csv`.
You can configure a filename with `--csvfile`.

You can use that file as input data for the HTTP-API,
or on the command line as follows:

```sh
/usr/share/ucs-school-import/scripts/ucs-school-user-import \
--conffile /usr/share/ucs-school-import/configs/user_import_http-api.json \
--user_role <role> \
--school <OU> \
--infile test_users_2017-09-07_16:09:46.csv \
--source_uid <OU>-<role> \
--verbose
```

### Use UMC module for import

- Sign in as `Administrator` with `$BROWSER`.
- Open the `schoolimport` module.
  - Result: "The permissions to perform a user import are not sufficient enough."

#### Add user to group with required permissions on school and user role

Add the user `astaff` to the group `<OU>-import-all`.

```sh
udm groups/group modify \
--dn cn="$OU-import-all,cn=groups,ou=$OU,$ldap_base" \
--append users="uid=astaff,cn=mitarbeiter,cn=users,ou=$OU,$ldap_base"
```

### Success

- Sign in as `astaff` with `$BROWSER`.
- Open the `schoolimport` module.
  - Select `<OU>` and "Staff".
  - Result: "UserImportJob #1 (dry-run) ended successfully."
  - Click **Start Import**.
    - The *Overview User Imports* page opens.
    - Result: "A new import of Staff users at school $OU has been started. The import has the ID 2."
    - Very nice!

### Errors, log file, summary, and passwords of new users

All input and output of an import job,
including the log files,
are located in the `/var/lib/ucs-school-import/jobs/<year>/<job id>/` directory.

## Nachfolgend evtl. veraltete Infos

**TODO:** Überprüfe Aktualität.

---

### Ziel

Die in diesem Paket enthaltenen Skripte dienen der spezifischen Administration
einer UCS@school-Domäne,
genauer dem Import von Benutzern (Schüler/Lehrer),
Netzwerken und Rechnern.

### Skripte

Alle Skripte liegen unter /usr/share/ucs-school-import/scripts.
Ausgangspunkt ist das Skript "ucs-school-import",
alle anderen Skripte sind nur symbolische Links auf diese Datei.

Alle Skripte legen automatisch eine Schule (also deren ou-Baum im LDAP) an,
sobald ein Element in dieser Schule angelegt werden soll
(entspricht der Funktionalität von create_ou).

#### Schule anlegen

Um eine Schule anzulegen,
kann das Skript "create_ou" aufgerufen werden,
als Option wird dabei die Schulnummer übergeben (z.B. "create_ou 308").
Das sollte besonders _vor_ der Installation eines Schulservers erfolgen,
ansonsten wird dieser an falscher Stelle im LDAP angelegt.

#### Benutzer importieren

Das Importieren von neuen oder geänderten Benutzern erfolgt
durch den Aufruf des Skriptes "ucs-school-import"
mit dem Dateinamen als Option.

#### Netzwerk importieren

Netzwerke können in einer Datei zeilenweise einer Schule zugeordnet werden,
Trennzeichen ist ein Semikolon:

```text
<Schul-Nr>;<Netzwerk>
```

z.B.:

```text
308;10.101.69.0
```

Das Netzwerk wird mit Maske 255.255.255.0 angelegt,
dementsprechend sollte der Eintrag auf ".0" enden.
Mittels dieser Netzwerke werden entsprechende DNS- und DHCP-Zonen voreingestellt.
Der Import erfolgt dann durch import_networks mit dem Dateinamen als Option.
Per Default wird ein Bereich von IPs .10 bis .250
für die freie Vergabe (siehe unten) voreingestellt.

#### Computer importieren

Computer werden in einer Datei zeilenweise mit Tab als Trennzeichen definiert
und über import_computer mit dem Dateinamen als Option angelegt.
Format der Datei ist:

```text
<computertyp>;<computername>;<MAC>;<Schul-Nr>;<IP oder Netzwerk>
```

z.B.:

```text
windows;winrechner;00:11:22:33:44:56;10;10.0.101.0
```

Wird der Rechner einem bereits angelegten Netzwerk zugeordnet
(IP endet auf .0),
wird die IP automatisch vergeben,
der Computer bekommt einen DHCP- und einen DNS-Eintrag.
