.. SPDX-FileCopyrightText: 2021-2026 Univention GmbH
..
.. SPDX-License-Identifier: AGPL-3.0-only

.. _school-windows-general:

********************************************************
Integration und Verwaltung von Microsoft Windows-Clients
********************************************************

Microsoft Windows-Clients werden in |UCSUCS| (UCS) mithilfe von Samba integriert
und verwaltet. Die Windows-Clients authentifizieren sich dabei gegen den
Samba-Server. Auch Datei- und Druckdienste werden für die Windows-Clients über
Samba bereitgestellt. Weitere Hinweise finden sich in
:ref:`school-windows-samba`.

Die Netzkonfiguration der Clients kann zentral über in UCS integrierte DNS- und
DHCP-Dienste durchgeführt werden. Weitere Hinweise finden sich in
:ref:`school-schoolcreate-computers-import`.

Beim Import von neuen Benutzern des Edukativnetzes über die Importskripte oder
über den Assistenten in der UMC werden automatisch windows-spezifische
Einstellungen zum Profilpfad und zum Heimatverzeichnispfad vorgenommen. Weitere
Hinweise finden sich in :ref:`school-setup-generic-windows-attributes`.

Auf den Windows-Clients der Schüler kann die Software *Veyon* installiert
werden. Sie erlaubt es Lehrern, über ein UMC-Modul den Desktop der Schüler
einzuschränken und z.B. Bildschirme und Eingabegeräte zu sperren. Außerdem kann
ein Übertragungsmodus aktiviert werden, der die Bildschirmausgabe des Desktops
des Lehrers auf die Schülerbildschirme überträgt. Die Installation von *Veyon*
wird in :ref:`school-windows-veyon` beschrieben.

Aufgrund einiger Limitierungen (u.a. von *Veyon*) kann auf Windows-Terminalservern
nicht der volle Funktionsumfang von |UCSUAS| genutzt werden. Die Verwendung von
Terminalservern mit |UCSUAS| wird daher nicht unterstützt.

.. important::

   Die App :program:`UCS\@school Veyon Proxy` wird in Single-Server-Umgebungen,
   sowie auf edukativen Schulservern automatisch installiert. Sie wird von
   |UCSUAS| angesprochen und ist nicht zur manuellen Verwendung gedacht.

   Die App **darf nicht** manuell deinstalliert werden.

.. _school-windows-samba:

Anmeldedienste mit Samba
========================

|UCSUAS| integriert *Samba 4*. Die Unterstützung von Domänen-, Verzeichnis- und
Authentifizierungsdiensten, die kompatibel zu Microsoft Active Directory sind,
erlauben den Aufbau von Active Directory-kompatiblen Windows-Domänen. Diese
ermöglichen u.a. die Verwendung der von Microsoft bereit gestellten Werkzeuge
beispielsweise für die Verwaltung von Benutzern oder Gruppenrichtlinien (GPOs).
Univention hat die benötigten Komponenten für die Bereitstellung von Active
Directory kompatiblen Domänendiensten mit Samba 4 getestet und in enger
Zusammenarbeit mit dem Samba-Team in UCS integriert.

.. caution::

   Bei der Verwendung von Samba 4 in einer Multi-Server-Umgebung ist es zwingend
   erforderlich, dass alle Windows-Clients ihren jeweiligen Schul-DC als
   DNS-Server verwenden, um einen fehlerfreien Betrieb zu gewährleisten.

   Windows-Clients des Edukativnetzes, die ihre DNS-Einstellungen über DHCP
   beziehen, erhalten in der Standardeinstellung automatisch die IP-Adresse des
   Schul-DCs als DNS-Server zugewiesen. Dafür wird beim Joinen eines
   Schulservers automatisch am unter dem Schul-OU-Objekt liegenden
   DHCP-Container eine DHCP-DNS-Richtlinie verknüpft. Das automatische
   Verknüpfen dieser Richtlinie kann über das Setzen einer UCR-Variable auf dem
   |UCSPRIMARYDN| *und* dem Schulserver deaktiviert werden. Die folgende
   Variable muss vor der Installation von |UCSUAS| oder dem Update des Systems
   gesetzt werden:

   .. code-block:: console

      $ ucr set ucsschool/import/generate/policy/dhcp/dns/set_per_ou=false


   Dies lässt sich am besten über eine UCR-Richtlinie für die gesamte
   |UCSUAS|-Domäne erledigen. Wurde die Variable versehentlich nicht gesetzt,
   werden automatisch fehlende DHCP-DNS-Richtlinien wieder angelegt und mit den
   entsprechenden DHCP-Container der Schul-OU-Objekte verknüpft. Dies kann
   gerade in Verwaltungsnetzen zu Fehlfunktionen führen (siehe auch
   :ref:`structure-edunet-vs-adminnet`).

Bei Neuinstallationen von |UCSUAS| wird standardmäßig Samba 4 installiert.
Umgebungen, die von einer Vorversion aktualisiert werden, müssen von Samba 3 auf
Samba 4 migriert werden. Das dafür notwendige Vorgehen ist unter der folgenden
URI dokumentiert: :uv:help:`UCS\@school Samba 3 to Samba 4 Migration
<21846>`.

Weiterführende Hinweise zur Konfiguration von Samba finden sich in
:ref:`windows-services-for-windows` in :cite:t:`ucs-manual`.

.. _school-windows-samba-keycloak-kerberos:

Kerberos-Anmeldung an Keycloak auf Schulservern und Verwaltungsservern einrichten
---------------------------------------------------------------------------------

Benutzer an Windows-Clients können sich mit ihrem Kerberos-Ticket
ohne erneute Passworteingabe an Keycloak anmelden,
zum Beispiel im Univention Portal.
Dafür muss das Samba auf dem Schulserver oder Verwaltungsserver
den Service Principal Name (SPN) von Keycloak kennen.
Beim Domänenbeitritt eines Schulservers oder Verwaltungsservers
trägt das Join-Skript :file:`98ucs-school-replica-keycloak-spn.inst`
den SPN automatisch ein.

Jeder Schulserver und Verwaltungsserver betreibt ein eigenes Samba.
Der S4-Connector überträgt den SPN nicht in dieses Samba,
und das Join-Skript der App Keycloak trägt ihn dort ebenfalls nicht ein.
Wenn Sie die App Keycloak erst installieren,
nachdem die Schulserver und Verwaltungsserver der Domäne beigetreten sind,
müssen Sie den SPN deshalb auf jedem dieser Server nachtragen:

#. Führen Sie das Join-Skript auf dem Server als Benutzer ``root`` erneut aus:

   .. code-block:: console

      $ univention-run-join-scripts --force --run-scripts 98ucs-school-replica-keycloak-spn.inst

   Das Kommando fragt nach dem Benutzernamen und dem Passwort eines Join-Accounts,
   zum Beispiel ``Administrator``.

#. Prüfen Sie, ob der SPN eingetragen ist:

   .. code-block:: console

      $ samba-tool spn list krbkeycloak

   Die Ausgabe enthält den Eintrag :samp:`HTTP/{FQDN}`.
   ``FQDN`` steht dabei für den vollqualifizierten Namen von Keycloak
   aus der UCR-Variable :envvar:`ucs/server/sso/uri`,
   in der Standardeinstellung :samp:`ucs-sso-ng.{Domänenname}`.

.. seealso::

   :cite:t:`keycloak-app`:

   :ref:`kerberos-authentication`
      zum Einrichten der Webbrowser für die Kerberos-Anmeldung an Keycloak

.. _school-windows-shares:

Server für Dateifreigaben
=========================

Beim Anlegen einer neuen Klasse bzw. eines Benutzers wird automatisch eine
Klassenfreigabe für die Klasse bzw. eine Heimatverzeichnisfreigabe für den
Benutzer eingerichtet. Der für die Einrichtung der Freigabe notwendige
Dateiserver wird in den meisten Fällen ohne manuellen Eingriff bestimmt. Dazu
wird am Schul-OU-Objekt bei der Registrierung einer Schule automatisch der in
der |UCSUMC| angegebene Schulserver als Dateiserver jeweils für Klassen- und
Benutzerfreigaben hinterlegt.

Die an der Schul-OU hinterlegte Angabe bezieht sich ausschließlich auf neue
Klassen- und Benutzerobjekte und hat keinen Einfluss auf bestehende Objekte im
LDAP-Verzeichnis. Durch das Bearbeiten der entsprechenden Schul-OU im UMC-Modul
*LDAP-Verzeichnis* können die Standarddateiserver für die geöffnete Schul-OU
nachträglich modifiziert werden.

Es ist zu beachten, dass die an der Schul-OU hinterlegten Dateiserver nur in
einer Multi-Server-Umgebung ausgewertet werden. In einer Single-Server-Umgebung
wird für beide Freigabetypen beim Anlegen neuer Objekte immer der |UCSPRIMARYDN|
als Dateiserver konfiguriert.

.. _school-windows-samba4netlogon:

Netlogon-Skripte für Samba 4 Umgebung
=====================================

In UCS-Umgebungen mit mehreren Samba 4 Domänencontrollern werden in der
Standardeinstellung alle Dateien der *NETLOGON*-Dateifreigabe automatisch (durch
die *SYSVOL*-Replikation) zwischen allen Samba 4 Domänencontrollern repliziert.
Beim Einsatz von |UCSUAS| kann es bei der Verwendung von domänenweiten
Benutzerkonten und benutzerspezifischen Netlogon-Skripten zu
Synchronisationskonflikten kommen. Konflikte können ebenfalls bei eigenen,
standortbezogenen Netlogon-Skripten auftreten.

In diesen Fällen ist es ratsam, die Synchronisation der *NETLOGON*-Freigabe zu
unterbinden, indem ein abweichendes Verzeichnis für die *NETLOGON*-Freigabe
definiert wird. Das Verzeichnis darf dabei nicht unterhalb der
*SYSVOL*-Dateifreigabe (:file:`/var/lib/samba/sysvol/{REALM}/`) liegen.

Das folgende Beispiel setzt das Verzeichnis der *NETLOGON*-Freigabe auf
:file:`/var/lib/samba/netlogon/` und passt ebenfalls das Verzeichnis für die
automatisch generierten Benutzer NETLOGON-Skripte an:

.. code-block:: console

   $ ucr set samba/share/netlogon/path=/var/lib/samba/netlogon
   $ ucr set ucsschool/userlogon/netlogon/path=/var/lib/samba/netlogon/user


Die zwei UCR-Variablen müssen auf allen Samba 4 Domänencontrollern gesetzt
werden. Dies kann z.B. in der UMC über eine UCR-Richtlinien global definiert
werden. Nach der Änderung müssen die Dienste ``samba`` und
``univention-directory-listener`` neu gestartet werden:

.. code-block:: console

   $ service samba restart
   $ service univention-directory-listener restart


.. _school-windows-desktop-mode:

Verknüpfungen ohne VBScript
===========================

Die benutzerspezifischen Netlogon-Skripte sind in VBScript geschrieben.
VBScript wurde von Microsoft als veraltet markiert und wird in zukünftigen
Windows-Versionen nicht mehr standardmäßig zur Verfügung stehen. Der
Netlogon-Modus (:envvar:`ucsschool/userlogon/windows/mode` mit dem Wert
``netlogon``) und das benutzerspezifische VBScript sind deshalb abgekündigt und
werden in einer zukünftigen Version von |UCSUAS| entfernt.

Als Alternative erzeugt |UCSUAS| die Verknüpfungen auf dem Desktop der Benutzer
direkt auf dem Dateiserver. |UCSUAS| legt sie in einem Verzeichnis pro Benutzer
in der *NETLOGON*-Freigabe ab, aus dem ein Batch-Skript sie bei der Anmeldung
auf den lokalen Desktop kopiert. Aktualisieren Sie zuerst das Paket
:program:`ucs-school-netlogon` auf allen Servern, auf denen es installiert ist.
Aktivieren Sie diesen Modus dann mit den folgenden Befehlen auf dem
|UCSPRIMARYDN| und allen Schulservern:

.. code-block:: console

   $ ucr set ucsschool/userlogon/windows/mode=shortcuts \
       'ucsschool/netlogon/ucs-school-netlogon-user-logonscripts/script=user\ucs-school-desktop-shortcuts.cmd' \
       ucsschool/import/set/netlogon/script/path=ucs-school-logon.cmd
   $ univention-directory-listener-ctrl resync ucs-school-user-logonscript

Die zweite Variable ersetzt das benutzerspezifische VBScript durch das
Batch-Skript :file:`ucs-school-desktop-shortcuts.cmd`, das für alle Benutzer
identisch ist. Es liegt neben den Verzeichnissen, die es ausliest. Die
Installation des Pakets legt es dort ab.

Die dritte Variable ersetzt das VBScript :file:`ucs-school-logon.vbs`, das
der Windows-Client bei der Anmeldung startet und das die übrigen
Anmeldeskripte ausführt, durch das Batch-Skript :file:`ucs-school-logon.cmd`.
|UCSUAS| legt beide Skripte in der *NETLOGON*-Freigabe ab. Welches ein
Windows-Client startet, legt das Anmeldeskript des Benutzers fest. Der Import
trägt das Batch-Skript bei neuen Benutzern ein.

Die App :program:`UCS@school Kelvin REST API`
(:ref:`school-setup-kelvin-rest-api`) liest die dritte Variable aus der
Konfiguration ihres Containers. Setzen Sie die Variable dort ebenfalls und
starten Sie die App neu, auf jedem System, auf dem die App installiert ist:

.. code-block:: console

   $ univention-app shell ucsschool-kelvin-rest-api \
       ucr set ucsschool/import/set/netlogon/script/path=ucs-school-logon.cmd
   $ univention-app restart ucsschool-kelvin-rest-api

Sonst trägt die App bei neuen Benutzern und beim Schulwechsel eines Benutzers
weiterhin das VBScript ein.

Bestehende Benutzer starten weiterhin das VBScript, bis Sie das Batch-Skript bei
ihnen eintragen. Speichern Sie dazu das folgende Skript auf dem |UCSPRIMARYDN|
als :file:`migrate-logon-script.py`:

.. code-block:: python

   from univention.admin.uldap import getAdminConnection

   lo, _ = getAdminConnection()
   for dn in lo.searchDn("(sambaLogonScript=ucs-school-logon.vbs)"):
       lo.modify(
           dn, [("sambaLogonScript", [b"ucs-school-logon.vbs"], [b"ucs-school-logon.cmd"])]
       )

Führen Sie das Skript anschließend aus:

.. code-block:: console

   $ python3 migrate-logon-script.py

Setzen Sie die Variablen immer gemeinsam. Die erste legt fest, was
der Dateiserver erzeugt, die anderen, was der Windows-Client bei der Anmeldung
ausführt. Passen sie nicht zusammen, erhalten die Clients keine oder veraltete
Verknüpfungen oder führen weiterhin ein VBScript aus. Der Dienst schreibt in
diesem Fall beim Start eine Warnung in die Logdatei
:file:`/var/log/univention/ucs-school-user-logonscript-daemon.log`. Die Werte
der beiden Modi sind:

.. list-table::
   :header-rows: 1
   :widths: 4 3 3

   * - Einstellung
     - Netlogon-Modus
     - Verknüpfungen ohne VBScript

   * - :envvar:`ucsschool/userlogon/windows/mode`
     - ``netlogon`` (Standard)
     - ``shortcuts``

   * - :envvar:`ucsschool/netlogon/ucs-school-netlogon-user-logonscripts/script`
     - ``user\%USERNAME%.vbs`` (Standard)
     - ``user\ucs-school-desktop-shortcuts.cmd``

   * - :envvar:`ucsschool/import/set/netlogon/script/path`
     - ``ucs-school-logon.vbs`` (Standard) oder ``ucs-school-logon.cmd``
     - ``ucs-school-logon.cmd``

   * - Anmeldeskript der Benutzer
     - ``ucs-school-logon.vbs`` oder ``ucs-school-logon.cmd``
     - ``ucs-school-logon.cmd``

Um zum Netlogon-Modus zurückzukehren, führen Sie die folgenden Befehle auf dem
|UCSPRIMARYDN| und allen Schulservern aus:

.. code-block:: console

   $ ucr set ucsschool/userlogon/windows/mode=netlogon \
       'ucsschool/netlogon/ucs-school-netlogon-user-logonscripts/script=user\%USERNAME%.vbs'
   $ univention-directory-listener-ctrl resync ucs-school-user-logonscript

Das Anmeldeskript der Benutzer und
:envvar:`ucsschool/import/set/netlogon/script/path` müssen Sie dafür nicht
zurücksetzen, da das Batch-Skript :file:`ucs-school-logon.cmd` auch das
benutzerspezifische VBScript startet.

Heben Sie außerdem die Verknüpfung der Gruppenrichtlinien aus
:ref:`school-windows-desktop-mode-gpo` mit den OUs der Schulen auf. Sonst legen
Gruppenrichtlinie und Netlogon-Skript beide eine Verknüpfung *Meine Dateien* an,
und mit :envvar:`ucsschool/userlogon/myshares/enabled` setzen beide die Ordner
der persönlichen Dateien.

Wenn Sie das Verzeichnis der Netlogon-Skripte nachträglich ändern (siehe
:ref:`school-windows-samba4netlogon`), legen Sie das Batch-Skript mit dem
folgenden Befehl erneut dort ab:

.. code-block:: console

   $ dpkg-reconfigure ucs-school-netlogon-user-logonscripts

Die Verknüpfungen liegen in der *NETLOGON*-Freigabe und nicht in der
Heimatfreigabe, da das Heimatverzeichnis eines Benutzers erst bei dessen erster
Anmeldung entsteht (:envvar:`homedir/create`). Für einen neu angelegten Benutzer
kann |UCSUAS| die Verknüpfungen dort also nicht rechtzeitig erzeugen. Das
Verzeichnis eines Benutzers ist, wie das benutzerspezifische VBScript im
Netlogon-Modus, für alle Benutzer der Domäne lesbar.

Der Desktop der Benutzer bleibt in diesem Modus lokal. Eine Umleitung des
Desktops in die Heimatfreigabe (*Ordnerumleitung*) ist ebenfalls möglich. Der
Desktop ist dann aber bei einer Anmeldung mit zwischengespeicherten
Anmeldedaten oder bei einem Ausfall des Dateiservers nicht verfügbar.

Das Batch-Skript kopiert die Symbole der Verknüpfungen bei der Anmeldung nach
:file:`C:\\Users\\Public\\ucsschool\\icons`. Windows löst das Symbol einer
:file:`*.URL`-Datei nur über einen lokalen absoluten Pfad auf und ignoriert
einen UNC-Pfad, auch wenn dieser erreichbar ist.

|UCSUAS| legt die Verknüpfungen als :file:`*.URL`-Dateien an, die der Explorer
als *Internetverknüpfung* führt. Eine :file:`*.LNK`-Datei ist nicht
möglich, da Windows das Ziel einer solchen Verknüpfung aus Shell-Objekten des
Netzwerkanbieters liest, die sich nicht auf dem Server erzeugen lassen.

In diesem Modus legt |UCSUAS| die Verknüpfungen zu den Freigaben des Benutzers
im Ordner aus :envvar:`ucsschool/userlogon/shares_foldername` an, die
Verknüpfung zur |UCSUMC| für Lehrkräfte
(:envvar:`ucsschool/userlogon/create_teacher_umc_link`,
:envvar:`ucsschool/userlogon/umclink/link`), die Verknüpfung zum
Univention Portal (:envvar:`ucsschool/userlogon/create_ucs_portal_link`,
:envvar:`ucsschool/userlogon/portallink/link`) und die
Laufwerksverbindungen (:envvar:`ucsschool/userlogon/create_drive_mappings`).
Symbole für den Ordner und die Verknüpfungen
(:envvar:`ucsschool/userlogon/shares_folder_icon`,
:envvar:`ucsschool/userlogon/other_links_icon`) setzt |UCSUAS| in diesem Modus
nicht. Die Umleitung der persönlichen Ordner und die Verknüpfung zum
Heimatverzeichnis konfigurieren Sie über Gruppenrichtlinien, siehe
:ref:`school-windows-desktop-mode-gpo`.

Die Laufwerksverbindungen sind dieselben wie im Netlogon-Modus: die gemeinsamen
Freigaben mit Laufwerksbuchstaben, standardmäßig ``M:`` für *Marktplatz*
(:envvar:`ucsschool/userlogon/commonshares/letter/Marktplatz`), und die
Klassenfreigabe, standardmäßig ``K:``
(:envvar:`ucsschool/userlogon/classshareletter`). Ist ein Benutzer in mehreren
Klassen, wird das Laufwerk für eine der Klassen verbunden. Das Batch-Skript
verbindet die Laufwerke bei jeder Anmeldung neu, daher zeigt ``K:`` nach dem
Umbenennen einer Klasse beim Schuljahreswechsel auf die umbenannte Freigabe. Ein Schulserver
verbindet nur Freigaben, die auf ihm selbst liegen
(:envvar:`ucsschool/userlogon/shares/validservers`). Benutzer mehrerer Schulen
erhalten so die Laufwerke der Schule, an deren Windows-Client sie sich anmelden.

Die Laufwerksbuchstaben dürfen sich nicht mit dem Laufwerk des
Heimatverzeichnisses (:envvar:`samba/homedirletter`) überschneiden. Entfernen
Sie Laufwerkszuordnungen aus Gruppenrichtlinien, die dieselben Buchstaben
verwenden, da sonst bei der Anmeldung zwei Zuordnungen um denselben Buchstaben
konkurrieren.

Wenn Sie :envvar:`ucsschool/userlogon/shares_foldername` ändern oder
:envvar:`ucsschool/userlogon/create_shortcuts` auf ``false`` setzen, entfernt
|UCSUAS| den bisherigen Ordner nur aus der *NETLOGON*-Freigabe. Auf den
Desktops bleibt er mit den bisherigen Verknüpfungen erhalten, wie im
Netlogon-Modus. Entfernen Sie den Ordner dort, zum Beispiel mit einer
Gruppenrichtlinie, die den Ordner ``%USERPROFILE%\Desktop\ORDNERNAME`` löscht.
Ersetzen Sie ``ORDNERNAME`` durch den bisherigen Namen des Ordners.

.. note::

   Das Batch-Skript spiegelt das Verzeichnis mit den Verknüpfungen bei jeder
   Anmeldung aus der *NETLOGON*-Freigabe auf den Desktop und entfernt dabei
   Dateien, die Benutzer dort ablegen. Andere Dateien auf dem Desktop sind nicht
   betroffen.

.. _school-windows-desktop-mode-gpo:

Gruppenrichtlinien für Ordner und Verknüpfungen
-----------------------------------------------

Legen Sie die Gruppenrichtlinien auf einem Windows-Client der Domäne mit der
*Gruppenrichtlinienverwaltung* aus den Remote Server Administration Tools (RSAT)
als Domänen-Administrator an und verknüpfen Sie sie mit der OU der Schule. In einer Multi-Server-Umgebung muss dieser
Windows-Client den |UCSPRIMARYDN| als Domänencontroller verwenden, siehe
:ref:`school-windows-desktop-mode-gpo-multiserver`. Die Einstellungen ersetzen
die folgenden Funktionen des Netlogon-Skripts:

.. list-table::
   :header-rows: 1
   :widths: 4 6

   * - Netlogon-Skript
     - Gruppenrichtlinie

   * - Verzeichnis der persönlichen Dateien
       (:envvar:`ucsschool/userlogon/myshares/enabled`)
     - :menuselection:`Benutzerkonfiguration --> Richtlinien -->
       Windows-Einstellungen --> Ordnerumleitung`: *Dokumente* und *Bilder*
       jeweils mit *Standard* und *An folgenden Pfad umleiten*, Stammpfad
       ``%HOMESHARE%\Eigene Dateien`` für *Dokumente* und
       ``%HOMESHARE%\Eigene Dateien\Eigene Bilder`` für *Bilder*
       (:envvar:`ucsschool/userlogon/myshares/name`,
       :envvar:`ucsschool/userlogon/mypictures/name`). Das sind dieselben
       Ordner, die das Netlogon-Skript über das Laufwerk des
       Heimatverzeichnisses setzt. Ist
       :envvar:`ucsschool/userlogon/mysharespath` gesetzt, tragen Sie diesen
       Pfad als Stammpfad ein.

   * - Verknüpfung zum Heimatverzeichnis
       (:envvar:`ucsschool/userlogon/create_myfiles_link`)
     - :menuselection:`Benutzerkonfiguration --> Einstellungen -->
       Windows-Einstellungen --> Verknüpfungen`, Aktion *Ersetzen*, Name
       ``Meine Dateien``, Zieltyp *Dateisystemobjekt*, Speicherort *Desktop*,
       Zielpfad ``%HOMEDRIVE%%HOMEPATH%``. Anders als im Netlogon-Modus
       liegt die Verknüpfung direkt auf dem Desktop und nicht im Ordner aus
       :envvar:`ucsschool/userlogon/shares_foldername`.

Aktivieren Sie bei der Verknüpfung auf der Registerkarte *Gemeinsame
Optionen* die Option *Element entfernen, wenn es nicht mehr angewendet wird*.
Wird die Gruppenrichtlinie entfernt, entfernt Windows die Verknüpfung bei der
nächsten Anmeldung. Die Option setzt die Aktion *Ersetzen* voraus.

Bei der Ordnerumleitung darf die Option *Dem Benutzer exklusive Zugriffsrechte
für Dokumente erteilen* nicht gesetzt sein, da die Berechtigungen der
Heimatfreigabe von UCS verwaltet werden. Wählen Sie unter *Entfernen der
Richtlinie* die Option *Ordner nach Entfernen der Richtlinie am neuen
Speicherort belassen*. Gilt die Gruppenrichtlinie
nicht mehr, zeigen die Ordner dann weiter auf die Heimatfreigabe, wie nach dem
Abschalten der Umleitung im Netlogon-Modus. Mit der anderen Option kopiert
Windows die Dateien bei der nächsten Anmeldung in das lokale Profil jedes
Windows-Clients, an dem sich der Benutzer anmeldet. Legen Sie die
Option fest, bevor Sie die Gruppenrichtlinie verknüpfen. Windows übernimmt sie
nur, wenn es einen Ordner neu umleitet, etwa bei der ersten Anmeldung eines
Benutzers oder nach einer Änderung des Pfads. Für bereits umgeleitete Ordner
gilt eine spätere Änderung der Option nicht. Die Gruppenrichtlinienverwaltung warnt beim Speichern, dass
der Pfad kein UNC-Pfad ist, da sie ``%HOMESHARE%`` nicht auflösen kann. Der
Windows-Client löst die Variable bei der Anmeldung zur Heimatfreigabe des
Benutzers auf.

Legt Windows die Ordner bei der ersten Anmeldung eines Benutzers an, zeigt der
Explorer sie mit den Windows-Namen *Dokumente* und *Bilder* an. Ordner, die
bereits bestehen, zum Beispiel aus dem Netlogon-Modus, oder die bei einer
geänderten Ordnerumleitung angelegt werden, behalten im Explorer ihre Namen,
zum Beispiel *Eigene Dateien*. Die Pfade auf dem Dateiserver sind in beiden
Fällen dieselben.

.. caution::

   Die Gruppenrichtlinien gelten für die Benutzer der verknüpften OU an jedem
   Windows-Client der Domäne. Setzen Sie in einer Multi-Server-Umgebung
   :envvar:`ucsschool/userlogon/windows/mode` nicht auf allen Schulservern auf
   ``shortcuts``, betrifft das Benutzer mehrerer Schulen, die sich an einem
   Windows-Client einer anderen Schule anmelden:

   * Ist die Gruppenrichtlinie mit der OU des Benutzers verknüpft und läuft der
     Schulserver der anderen Schule im Netlogon-Modus, legen
     Gruppenrichtlinie und Netlogon-Skript beide eine Verknüpfung *Meine
     Dateien* an, und mit :envvar:`ucsschool/userlogon/myshares/enabled`
     setzen beide die Ordner der persönlichen Dateien.

   * Ist die Gruppenrichtlinie nicht mit der OU des Benutzers verknüpft und
     läuft der Schulserver der anderen Schule mit ``shortcuts``, erhält der
     Benutzer dort weder die Verknüpfung *Meine Dateien* noch die
     Ordnerumleitung.

Aktivieren Sie zusätzlich :menuselection:`Computerkonfiguration --> Richtlinien
--> Administrative Vorlagen --> System --> Anmelden --> Beim Neustart des
Computers und bei der Anmeldung immer auf das Netzwerk warten`. Ohne diese
Einstellung wendet Windows eine geänderte Ordnerumleitung erst bei der
übernächsten Anmeldung an.
Auch mit dieser Einstellung liest Windows die Gruppenrichtlinien bei der
Anmeldung aus einem lokalen Zwischenspeicher, den es im Hintergrund
aktualisiert. Eine geänderte, neu verknüpfte oder entfernte Gruppenrichtlinie
wirkt deshalb erst bei der Anmeldung nach dieser Aktualisierung.

Aktivieren Sie außerdem :menuselection:`Benutzerkonfiguration --> Richtlinien
--> Administrative Vorlagen --> System --> Ordnerumleitung --> Alle
umgeleiteten Ordner nicht automatisch offline verfügbar machen`. Ohne diese Einstellung
macht Windows die umgeleiteten Ordner auf jedem Windows-Client, an dem sich ein
Benutzer anmeldet, offline verfügbar und speichert dort eine Kopie seiner
Dateien. Die Einstellung verhindert nur neue Zuordnungen. Ordner, die Windows
bereits offline verfügbar gemacht hat, bleiben im Offlinedateien-Cache des
Windows-Clients.

.. note::

   Wurden Ordner bereits vorher umgeleitet, zum Beispiel in das
   Heimatverzeichnis, bleiben nach einer Änderung der Ordnerumleitung zwei
   Dinge zurück, da die Option *Den Inhalt von Dokumente an den neuen
   Speicherort verschieben* nicht gesetzt ist:

   * Die alten Ordner im Heimatverzeichnis, zum Beispiel :file:`My Pictures`.
     Verschieben Sie Dateien darin bei Bedarf und entfernen Sie die Ordner.
   * Die Offline-Kopien auf den Windows-Clients. Um den
     Offlinedateien-Cache eines Windows-Clients zu leeren, setzen Sie dort den
     Registrierungswert ``FormatDatabase`` (Typ ``REG_DWORD``, Wert ``1``)
     unter
     ``HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\CSC\Parameters``
     und starten den Windows-Client neu. Das löscht alle Offline-Kopien auf
     diesem Windows-Client, auch noch nicht synchronisierte Änderungen.

Die Verknüpfung der Gruppenrichtlinie darf nicht im Ordner aus
:envvar:`ucsschool/userlogon/shares_foldername` liegen. Das Batch-Skript
spiegelt diesen Ordner bei jeder Anmeldung aus der *NETLOGON*-Freigabe und
entfernt dabei alle Dateien, die dort nicht liegen.

.. _school-windows-desktop-mode-gpo-multiserver:

Gruppenrichtlinien in einer Multi-Server-Umgebung bearbeiten
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

In einer Multi-Server-Umgebung legen Sie Gruppenrichtlinien auf dem
|UCSPRIMARYDN| an und bearbeiten sie dort. Die empfohlene Grundkonfiguration
repliziert die *SYSVOL*-Freigabe nur vom |UCSPRIMARYDN| zu den Schulservern
(``samba4/sysvol/sync/from_downstream=false`` und
``samba4/sysvol/sync/from_upstream/delete=true``). Die Dateien einer
Gruppenrichtlinie, die auf einem Schulserver angelegt wurde, löscht die nächste
Synchronisation. Das Objekt der Gruppenrichtlinie bleibt dabei ohne
Einstellungen bestehen.

Ein Windows-Client der Schule erreicht den |UCSPRIMARYDN| nicht, da er seinen
Schulserver als DNS-Server verwendet und die Schulserver sich nicht im DNS der
Domäne als Domänencontroller eintragen. Die *Gruppenrichtlinienverwaltung*
bietet auf einem solchen Client unter :menuselection:`Domänencontroller ändern`
nur den Schulserver an. Verwenden Sie deshalb einen der folgenden
Windows-Clients:

* einen Verwaltungs-Client, der den |UCSPRIMARYDN| dauerhaft als DNS-Server
  verwendet und über den |UCSPRIMARYDN| der Domäne beigetreten ist
* einen Windows-Client der Schule, der für die Bearbeitung vorübergehend auf den
  |UCSPRIMARYDN| umgestellt wird

Installieren Sie für beide Varianten die *Gruppenrichtlinienverwaltung* (RSAT)
auf dem Windows-Client:

.. code-block:: powershell

   Add-WindowsCapability -Online -Name Rsat.GroupPolicy.Management.Tools~~~~0.0.1.0

Führen Sie die folgenden Befehle in einer PowerShell mit
Administratorrechten aus.

.. rubric:: Verwaltungs-Client einrichten

#. Stellen Sie den DNS-Server des Windows-Clients auf den |UCSPRIMARYDN| um und
   tragen Sie keinen Schulserver als DNS-Server ein:

   .. code-block:: powershell

      $i = (Get-NetAdapter | ? Status -eq 'Up').ifIndex
      Set-DnsClient -InterfaceIndex $i -RegisterThisConnectionsAddress $false
      Set-DnsClientServerAddress -InterfaceIndex $i -ServerAddresses <IP-Primary>

#. Treten Sie der Domäne bei:

   .. code-block:: powershell

      Add-Computer -DomainName <Domäne> -Credential <Domäne>\Administrator -Restart

#. Prüfen Sie nach dem Neustart, dass der Windows-Client den |UCSPRIMARYDN| als
   Domänencontroller verwendet:

   .. code-block:: powershell

      nltest /dsgetdc:<Domäne>

#. Öffnen Sie die *Gruppenrichtlinienverwaltung*, wählen Sie im Kontextmenü der
   Domäne :menuselection:`Domänencontroller ändern` und wählen Sie den
   |UCSPRIMARYDN|. Legen Sie die Gruppenrichtlinie an oder bearbeiten Sie sie
   und verknüpfen Sie sie mit der OU der Schule.

.. rubric:: Windows-Client der Schule vorübergehend umstellen

#. Stellen Sie den DNS-Server des Windows-Clients auf den |UCSPRIMARYDN| um und
   lassen Sie den Windows-Client den Domänencontroller neu suchen:

   .. code-block:: powershell

      $i = (Get-NetAdapter | ? Status -eq 'Up').ifIndex
      Set-DnsClientServerAddress -InterfaceIndex $i -ServerAddresses <IP-Primary>
      ipconfig /flushdns
      nltest /dsgetdc:<Domäne> /force

   Die Ausgabe von :command:`nltest` muss den |UCSPRIMARYDN| als
   Domänencontroller nennen.

#. Melden Sie sich als Domänen-Administrator an und bearbeiten Sie die
   Gruppenrichtlinie wie beim Verwaltungs-Client mit
   :menuselection:`Domänencontroller ändern` gegen den |UCSPRIMARYDN|.

#. Stellen Sie den DNS-Server anschließend wieder auf den Schulserver zurück.
   Bezieht der Windows-Client seine DNS-Einstellungen über DHCP, setzen Sie sie
   zurück:

   .. code-block:: powershell

      Set-DnsClientServerAddress -InterfaceIndex $i -ResetServerAddresses
      ipconfig /flushdns
      nltest /dsgetdc:<Domäne> /force

   Die Ausgabe von :command:`nltest` muss wieder den Schulserver nennen.

.. caution::

   Wählt die *Gruppenrichtlinienverwaltung* statt des |UCSPRIMARYDN| einen
   |UCSBACKUPDN|, gehen die Dateien der Gruppenrichtlinie ebenfalls verloren, da
   der |UCSPRIMARYDN| die *SYSVOL*-Freigabe nicht von anderen
   Domänencontrollern übernimmt.

Nach der nächsten Synchronisation liegen die Dateien der Gruppenrichtlinie
auf den Schulservern unter
:file:`/var/lib/samba/sysvol/{Domäne}/Policies/{GUID}/`.

.. _school-windows-veyon:

Computerraumüberwachung in |UCSUAS| mit Veyon
=============================================

`Veyon <https://veyon.io/de/>`__ ist eine freie und quelloffene Software zur
plattformübergreifenden Überwachung und Steuerung von Computern.
In |UCSUAS| können Sie *Veyon* verwenden,
um in Computerräumen die Computer von Schülern zu steuern und zu überwachen.

Sie können *Veyon* mit den folgenden Möglichkeiten nutzen:

* über die integrierte |UCSUAS|-Web-Oberfläche
* direkt über die von *Veyon* bereitgestellte Windows Applikation :program:`Veyon Master`.

Damit Sie die Web-Oberfläche nutzen können, müssen Sie die folgenden Installations- und Konfigurationsschritte abschließen:

#. :ref:`school-windows-veyon-clients-students`
#. :ref:`school-windows-veyon-config-web`

Alternativ können Sie die Rechner so einrichten,
dass Sie die Windows Applikation :program:`Veyon Master` verwenden.
Für :program:`Veyon Master` müssen Sie die folgenden Schritte abschließen:

#. :ref:`school-windows-veyon-clients-students`
#. :ref:`school-windows-veyon-clients-teachers`
#. :ref:`school-windows-veyon-master`

Lehrende, die den :program:`Veyon Master` verwenden,
finden Informationen im :external+veyon-docs:doc:`Veyon-Benutzerhandbuch <user/index>`.

Welche Möglichkeit Sie wählen,
hängt neben den verfügbaren Features auch von der Anzahl der gleichzeitig zu überwachenden Computer bzw. Computerräume ab.

.. important::

   Auf den Windows-Clients muss in jedem Fall sichergestellt werden,
   dass die installierte System-Firewall den Port ``11100`` nicht blockiert.
   Der offene Port ``11100`` ist Voraussetzung für eine funktionierende Veyon-Umgebung,
   da Veyon diesen Port für die Kommunikation mit dem Schulserver bzw. anderen Computern verwendet.

.. seealso::

   :external+veyon-docs:ref:`ConfImportExport` im Veyon-Administrationshandbuch
      für Information über Werkzeuge,
      die die Übertragung von Konfigurationen erleichtern.


.. _schools-windows-veyon-proxy-requirements:

Systemanforderungen des UCS\@school Veyon Proxy
-----------------------------------------------

Wenn Sie die integrierte Web-Oberfläche zur Überwachung der Computerräume verwenden,
steigen die Hardwareanforderungen an den Schulserver.
:numref:`schools-windows-veyon-proxy-requirements-table` liefert eine Orientierung über die Hardwareanforderungen.

Ein Computer gilt dabei als aktiv,
wenn er angeschaltet ist und sich in einem Computerraum befindet,
welcher zu diesem Zeitpunkt überwacht wird.

Computer, die nicht aktiv überwacht werden,
spielen für die Performance nur eine untergeordnete Rolle.

.. warning::
   Es gilt zu beachten, dass es sich hierbei um Messungen unter Laborbedingungen handelt.
   Die tatsächlichen Hardwareanforderungen können mitunter stark von den Angaben abweichen und sind zum Beispiel
   von der Bildschirmauflösung und aktiver Nutzung der Windowsrechner,
   sowie der tatsächlichen Leistung der Prozessorkerne abhängig.

.. list-table:: Minimale Systemressourcen unter Last
   :widths: 4 4 4
   :header-rows: 1
   :name: schools-windows-veyon-proxy-requirements-table

   * - Anzahl gleichzeitig aktiver Computer
     - Arbeitsspeicher
     - Ausgelastete Prozessoren
   * - 20
     - 500 MB
     - 2 vCPU / Threads
   * - 40
     - 1000 MB
     - 3 vCPU / Threads
   * - 80
     - 2000 MB
     - 6 vCPU / Threads
   * - 120
     - 3000 MB
     - 8 vCPU / Threads
   * - 200
     - 5000 MB
     - 12 vCPU / Threads

Die aufgeführten benötigten Systemressourcen wurden mit einem
``Intel® Xeon® Silver 4314 Prozessor`` gemessen.
Die Hardwareanforderungen können je nach Umgebung reduziert werden, indem die Einstellungen der Veyon Proxy App und des Computerraum Moduls
angepasst werden, wie in :ref:`school-windows-veyon-expert-config` beschrieben.
Für diese Messungen wurden die Einstellungen nicht angepasst.

.. note::

   Bei mehr als 200 gleichzeitig aktiven Computern empfehlen wir den direkten Einsatz von :program:`Veyon Master`, siehe :ref:`school-windows-veyon-master`.

.. _school-windows-veyon-clients-students:

Veyon Installation auf Windows-Clients von Schülern
---------------------------------------------------

Dieser Abschnitt beschreibt die Installation von *Veyon* auf den Schüler-PCs.
Für Informationen über die Administration über die |UCSUAS| Web-Oberfläche durch Lehrkräfte,
siehe :cite:t:`ucsschool-teacher`.

Für die Nutzung der Rechnerüberwachungs- und Präsentationsfunktionen in der
Computerraumverwaltung (siehe :ref:`ucsschool-modules`) wird
vorausgesetzt, dass auf den Windows-Clients die Software *Veyon* installiert
wurde und als Computerraum Backend des entsprechenden Computerraums *Veyon*
gesetzt ist (siehe :ref:`school-setup-generic-computerroom`).

.. versionadded:: 4.4v9

   Seit |UCSUAS| 4.4 v9 sind Windows-Binärpakete für die Open Source-Software
   *Veyon* in |UCSUAS| enthalten.

Die Binärpakete sind direkt über die Samba-Freigabe *Veyon-Installation* abruf-
und installierbar. Die Installationsdatei der 64-Bit Version von *Veyon* findet
sich auf dem Schulserver im Verzeichnis
:file:`/usr/share/ucs-school-veyon-windows/`.

Interoperabilitätstests zwischen |UCSUAS| und *Veyon* wurden ausschließlich mit
der von |UCSUAS| mitgelieferten *Veyon* Version unter Windows 7 und Windows 10 (64
Bit) durchgeführt.


.. _school-windows-veyon-fig1:

.. figure:: /images/veyon-installation.png
   :alt: *Veyon* Installation: Auswahl der Komponenten

   *Veyon* Installation: Auswahl der Komponenten

*Veyon* bringt ein Installationsprogramm mit, das durch alle notwendigen Schritte führt.
Installieren Sie *Veyon Service* sowie *Interception driver*.
Auf den Schüler-PCs ist kein :program:`Veyon Master` nötig.

.. _school-windows-veyon-config-web:

Veyon Konfiguration für die |UCSUAS| Web-Oberfläche
---------------------------------------------------

Falls eine direkte Steuerung über den :program:`Veyon Master` gewünscht ist, ist dieser
Abschnitt nicht notwendig und kann übersprungen werden.


Nach der Installation von *Veyon* auf dem Windows-Client muss das Programm mit
dem installierten *Veyon Configurator* für eine Schlüsseldatei-Authentifizierung
konfiguriert werden. Zunächst muss im *Veyon Configurator* unter
:menuselection:`Allgemein --> Authentifizierung` die Methode
Schlüsseldatei-Authentifizierung ausgewählt werden.
Anschließend muss unter :menuselection:`Allgemein --> Benutzergruppen` die Checkbox *Benutzergruppen von Domain einbeziehen* aktiviert werden.
Als *Benutzergruppen-Backend* wird der Standard *Systembenutzergruppen* verwendet.

.. _school-windows-veyon-fig2:

.. figure:: /images/veyon-auth-method.png
   :alt: *Veyon* Konfiguration: Auswahl der Authentifizierungs-Methode

   *Veyon* Konfiguration: Auswahl der Authentifizierungs-Methode

.. note::
   Falls ein *Veyon Configurator* mit Version 4.7 oder 4.8 verwendet wird, muss anstatt der Checkbox *Benutzergruppen von Domain einbeziehen*
   unter :menuselection:`Allgemein --> Benutzergruppen` die Checkbox *Verwendung von Domaingruppen aktivieren* unter
   :menuselection:`Zugriffskontrolle` aktiviert werden.

Schließlich muss der öffentliche Schlüssel importiert werden, damit der
Schulserver Zugriff auf das installierte *Veyon* Backend erhält. Der Import kann
mit :menuselection:`Authentifizierungsschlüssl --> Schlüssel importieren` durchgeführt
werden. Dort ist der *Veyon* Schlüssel des Schulservers anzugeben.

.. _school-windows-veyon-fig4:

.. figure:: /images/veyon-key-import.png
   :alt: *Veyon* Konfiguration: Schlüsselimport

   *Veyon* Konfiguration: Schlüsselimport

Der Schlüssel wird automatisch auf der SYSVOL-Freigabe des Schulservers unter
dem Namen der Schuldomäne unter :file:`scripts/veyon-cert_{SERVERNAME}.pem`
abgelegt. (U.U. liegt dort zusätzlich eine Datei :file:`veyon-cert.pem` *ohne*
den Namen des Servers. Diese sollte nicht verwendet werden.) Im Dialog
*Authentifizierungsschlüsselname* muss der Name *teacher* angegeben werden.
Außer den beschriebenen Konfigurationen müssen keine weiteren Anpassungen
vorgenommen werden.

Der Konfigurationstest im *Veyon Configurator* unter :menuselection:`Allgemein
--> Authentifizierung --> Testen` wird trotz korrekter Einrichtung fehlschlagen.
Die korrekte Einrichtung kann im *Computerraum* Modul überprüft werden. Hier
sollte sich der Punkt neben dem Namen des eingerichteten Windows Clients
dunkelgrau färben.

.. _school-windows-veyon-expert-config:

Performance-Optimierungen der App :program:`UCS\@school Veyon Proxy`
--------------------------------------------------------------------

.. caution::
   Dieser Abschnitt beschreibt ausschließlich Experteneinstellungen zur Optimierung und kann
   bei einer regulären Installation übersprungen werden. Die weiter unten beschriebenen Einstellung zum
   :program:`UCS\@school Veyon Proxy` werden ohne Verifikation direkt an den im Docker-Container
   enthaltenen Veyon Master weitergereicht.

.. note::
   Alle Einstellungen müssen auf dem edukativen Schulservern gemacht werden.

Ab Version *4.8.3.8-ucs1* des :program:`UCS\@school Veyon Proxy` stehen neue App-Einstellungen
zur Verfügung um Performance-Optimierungen zu definieren.

Die Einstellungen steuern die Verbindung zwischen :program:`UCS\@school Veyon Proxy` und den Windows-Clients.

- :envvar:`veyon/Master/ComputerMonitoringUpdateInterval`
- :envvar:`veyon/Master/ComputerMonitoringImageQuality`
- :envvar:`veyon/Core/ComputerStatePollingInterval`
- :envvar:`veyon/WebAPI/ConnectionIdleTimeout`

.. code-block:: bash
   :caption: App-Einstellungen werden wie folgt geändert, die App wird dabei neu gestartet.

   univention-app configure ucsschool-veyon-proxy --set veyon/WebAPI/ConnectionIdleTimeout=60

Die Einstellung :envvar:`veyon/Master/ComputerMonitoringImageQuality` bietet die Möglichkeit
die Qualität der VNC Verbindung zwischen den Windows-Clients und dem :program:`UCS\@school Veyon Proxy` zu ändern.
Der Wert ist von 0 (höchste Qualität) bis 4 (niedrigste Qualität) begrenzt.
Auf Stufe 4 können Kompressionsartefakte erkennbar sein,
ein Unterschied zwischen den Stufen ist meist nur im direkten Vergleich erkennbar.
Ist die Qualität niedrig eingestellt reduziert dies die Datenmenge,
die über die VNC Verbindung zwischen Windows-Clients und dem :program:`UCS\@school Veyon Proxy` übertragen wird.
Wir empfehlen Stufe 4 als Standardeinstellung.

Die Einstellungen :envvar:`veyon/Master/ComputerMonitoringUpdateInterval`
und :envvar:`veyon/Core/ComputerStatePollingInterval` steuern den Intervall,
in dem der :program:`UCS\@school Veyon Proxy` neue Screenshots und Statusupdates von Zielrechnern abfragt
und ist in Millisekunden angegeben.
Hierbei beträgt der maximal Wert 10000 msec, der Standardwert beträgt 1000 msec.
Das Minimum beider Werte bestimmt wie oft der :program:`UCS\@school Veyon Proxy` einen neuen Screenshot erzeugt.
Durch erhöhen der Werte kann die Prozessor- und Netzwerklast, des Systems, reduziert werden.

Die Einstellung :envvar:`veyon/WebAPI/ConnectionIdleTimeout` definiert die Zeit in Sekunden,
nach der eine inaktive VNC-Verbindung zwischen dem :program:`UCS\@school Veyon Proxy` und einem Windows-Client
geschlossen wird.
Wir empfehlen 60 Sekunden, der Wert sollte jedoch immer höher sein als die folgenden Computerraum Modul Einstellungen,
um zu Vermeiden das Verbindungen neu auf gebaut werden.

Performance-Optimierungen des :program:`Computerraum Moduls`
------------------------------------------------------------

Auch das Computerraum Modul bietet einige Einstellungen zur Performance-Optimierung.
Dabei zielen alle Einstellungen darauf, den :program:`UCS\@school Veyon Proxy` zu entlasten,
indem die Anzahl von Anfragen an den Proxy reduziert werden.

Die Einstellungen steuern die Verbindung zwischen |UCSUMC| und dem :program:`UCS\@school Veyon Proxy`.
Statusupdates und Screenshots werden vom :program:`UCS\@school Veyon Proxy` zwischen gespeichert.
Die folgenden UCR-Variablen steuern wie oft dieser Zwischenspeicher (Cache) abgefragt wird.

- :envvar:`ucsschool/umc/computerroom/update-interval`
- :envvar:`ucsschool/umc/computerroom/screenshot/interval`

Die Einstellung :envvar:`ucsschool/umc/computerroom/update-interval` steuert das Intervall in Sekunden, mit dem der Computerraum
Informationen zum eingeloggten Benutzer, sowie dem Sperrzustand von Monitor und Eingabegeräten, an der App, abfragt. Die Standardeinstellung beträgt 1 Sekunde.

Die Einstellung :envvar:`ucsschool/umc/computerroom/screenshot/interval` steuert das Intervall in Sekunden, mit dem der Computerraum
einen Screenshot des Computers abfragt. Der Standardwert beträgt 5 Sekunden.
Der Inhalt des Screenshots ändert sich nur,
wenn die App einen neuen Screenshot zwischenspeichert.

.. code-block:: bash
   :caption: Computerraum Einstellungen werden als UCR-Variablen gesetzt. Die UMC muss manuell neu gestartet und die UMC im Browser muss neu geladen werden, damit die Einstellungen greifen.

   ucr set ucsschool/umc/computerroom/update-interval=1
   service univention-management-console-server restart


.. _school-windows-veyon-clients-teachers:

Veyon Installation auf Windows-Clients von Lehrern
--------------------------------------------------

Dieser Abschnitt beschreibt die Installation von *Veyon* auf Lehrer-PCs.
Wenn Sie nur die |UCSUAS| Web-Oberfläche verwenden, können Sie diesen Abschnitt überspringen.

Sie können die *Veyon* Binärpakete direkt über die Samba-Freigabe *Veyon-Installation* abrufen und installieren.
Die Installationsdatei der 64-Bit Version von *Veyon* finden Sie auf dem Schulserver im Verzeichnis
:file:`/usr/share/ucs-school-veyon-windows/`.

Univention hat Interoperabilitätstests zwischen |UCSUAS| und *Veyon* mit
der von |UCSUAS| mitgelieferten *Veyon* Version unter Windows 7 und Windows 10 (64
Bit) durchgeführt.

*Veyon* bringt ein Installationsprogramm mit, das durch alle notwendigen Schritte führt.
Während der Installation müssen Sie alle aufgelisteten Komponenten installieren.

.. _school-windows-veyon-fig5:

.. figure:: /images/veyon-installation-teacher.png
   :alt: *Veyon* Installation: Auswahl der Komponenten

   *Veyon* Installation: Auswahl der Komponenten

Für eine erfolgreiche Authentifizierung zwischen Lehrer- und Schüler-PCs
zur Überwachung und Steuerung wählen Sie entweder die *Anmeldeauthentifizierung* oder die *Schlüsselauthentifizierung*
im Abschnitt *Allgemein* des *Veyon Configurator*, sowohl auf den Lehrer- als auch auf den Schüler-PCs.
Weitere Details finden Sie unter :external+veyon-docs:ref:`ConfAuthentication` im Veyon-Administrationshandbuch.

.. tip::

   Bei einer Migration von der |UCSUAS| Web-Oberfläche hin zum :program:`Veyon Master` können Sie die bestehenden
   Schlüssel wiederverwenden. Kopieren Sie den privaten Schlüssel :file:`/etc/ucsschool-veyon/key.pem`
   von dem Schulserver auf den Lehrer-Computer und importieren Sie diesen mit dem *Veyon Configurator*.
   Eine Änderung der Schüler-PCs ist damit nicht notwendig.

.. _school-windows-veyon-master:

Einrichten des :program:`Veyon Master`
--------------------------------------

Alternativ zur Kontrolle von Computern über die Computerraum-Weboberfläche von |UCSUAS| können Sie :program:`Veyon Master` direkt verwenden.
Gehen Sie durch die nachfolgenden Konfigurationsschritte, um :program:`Veyon Master` auf mehreren Computern einzurichten.

.. tip::

   Es gibt Integrationstests für *Veyon*,
   die Sie nach Abschluss aller Konfigurationsschritte im Veyon Configurator durchführen können.
   Die Tests müssen erfolgreich sein.
   Die Tests finden Sie auf der letzten Seite der *LDAP-Basic* Einstellungen.


.. note::

   Zu allen Bildern der grafischen Benutzerschnittstelle des Veyon Configurator
   enthält dieses Kapitel ergänzend Programmblöcke in PowerShell,
   die auf die Veyon CLI zurückgreifen.
   Sie können die Programmblöcke z.B. als Bausteine zur Automatisierung verwenden.

.. _school-windows-veyon-master-create-user:

Erstellen eines Veyon Benutzers
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Erstellen Sie ein :external+uv-manual:ref:`einfaches Authentisierungskonto <users-general>`
auf dem Primary Directory Node mit dem UMC-Modul :guilabel:`Benutzer`.
*Veyon* verwendet das Authentisierungskonto für die LDAP-Verbindung.
:numref:`school-windows-veyon-master-create-user-cli` zeigt die Erstellung des Kontos auf der
Kommandozeile.

.. code-block:: bash
   :caption: Einrichten eines einfachen Authentisierungskonto mit UDM.
   :name: school-windows-veyon-master-create-user-cli

   VEYON_PASSWORD="veyon-user-account-password"  # Passen Sie dieses Passwort an!
   SCHOOL_NAME="school1"

   udm users/ldap create --position "cn=users,ou="$SCHOOL_NAME",$(ucr get ldap/base)" \
      --set username="veyon-$SCHOOL_NAME" \
      --set lastname="veyon-$SCHOOL_NAME" \
      --set password="$VEYON_PASSWORD"

LDAP-Basiseinstellungen
~~~~~~~~~~~~~~~~~~~~~~~

Als nächstes müssen Sie die Einstellungen für die Authentisierung setzen.
Hierfür können Sie sowohl den *Veyon Configurator* als auch die ``veyon-cli`` Kommandozeilen-Schnittstelle verwenden.
Beide Werkzeuge wurden in den vorangegangenen Schritten mit *Veyon* auf den Windows-Clients installiert.
Viele der Einstellungen in diesem Abschnitt hängen von der Umgebung ab und müssen angepasst werden.
Die Kommentare am Ende einer Zeile mit ``veyon-cli config set ...`` verweisen auf die Kennzeichnung in der grafischen Benutzeroberfläche des *Veyon Configurator*.

Vor der Ausführung der Befehle in :numref:`school-windows-veyon-master-ldap-settings-cli`
müssen Sie das öffentliche Zertifikat der Zertifizierungsstelle der UCS Domäne auf den lokalen Rechner kopieren.
Das Wurzelzertifikat können Sie über die |UCSUMC| herunterladen.
Setzen Sie anschließend die Variable ``$CA_CERTIFICATE_PATH`` auf den Wert,
der dem Pfad des Zertifikats entspricht.
Wenn Sie die grafische Benutzeroberfläche zur Konfiguration verwenden, muss der Dateipfad
manuell eingetragen werden, da bei der interaktiven Dateiauswahl nur PEM-Dateien angezeigt werden.

..
   The comment at the end of a 'config set' statement corresponds to the
   label of the option in the Veyon configurator interface.

.. code-block:: powershell
   :caption: Setzen der LDAP-Basiseinstellungen über die Veyon Kommandozeilen-Schnittstelle
   :name: school-windows-veyon-master-ldap-settings-cli

   # Diese Variablen müssen auf das Zielsystem angepasst werden:
   $LDAP_BASE = 'dc=univention,dc=de'
   $SCHOOL_FQDN = 'school1.univention.de'
   $VEYON_USER = "uid=veyon-school1,cn=users,ou=school1,$LDAP_BASE"
   $VEYON_PASSWORD = 'veyon-user-account-password'  # Passen Sie dieses Passwort an!
   $CA_CERTIFICATE_PATH = 'path-to-tls-ldap-certificate'

   cd 'C:\Program Files\Veyon\'

   .\veyon-cli config set LDAP/ServerHost "$SCHOOL_FQDN"  # LDAP-Server
   .\veyon-cli config set LDAP/ServerPort 7389  # LDAP-Port
   .\veyon-cli config set LDAP/BindPassword $VEYON_PASSWORD # Bind-Passwort
   .\veyon-cli config set LDAP/BindDN "$VEYON_USER"  # Bind-DN

   .\veyon-cli config set LDAP/ConnectionSecurity 1  # Verschlüsselungsprotokoll (1 = TLS)
   .\veyon-cli config set LDAP/TLSVerifyMode 2  # TLS-Zertifikatsüberprüfung
   .\veyon-cli config set LDAP/TLSCACertificateFile "$CA_CERTIFICATE_PATH"  # Benutzerdefinierte CA-Zertifikatsdatei
   .\veyon-cli config set LDAP/UseBindCredentials true  # Bind-Zugangsdaten verwenden

   .\veyon-cli config set LDAP/BaseDN "$LDAP_BASE"  # Fester Base-DN
   .\veyon-cli config set NetworkObjectDirectory/Plugin '{6f0a491e-c1c6-4338-8244-f823b0bf8670}'  # Backend (Setzt das Netzwerkobjektverzeichnis zu "LDAP Basic ...")



.. figure:: /images/veyon-master-configuration-ldap-base-settings.png
   :alt: :program:`Veyon Master` Konfiguration: Beispiel für LDAP Grundeinstellungen

   :program:`Veyon Master` Konfiguration: Beispiel für LDAP Grundeinstellungen

.. _school-windows-veyon-master-ldap-env:

LDAP-Umgebungseinstellungen
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Die folgenden Einstellungen sind so gewählt, dass Standorte im :program:`Veyon Master` den Computerräumen
von |UCSUAS| entsprechen.

.. code-block:: powershell
   :caption: Setzen der LDAP-Umgebungseinstellungen über die Veyon Kommandozeilen-Schnittstelle

   cd 'C:\Program Files\Veyon\'

   .\veyon-cli config set LDAP/RecursiveSearchOperations true  # Rekursive Suchoperationen in Objektbäumen durchführen
   .\veyon-cli config set LDAP/UserLoginNameAttribute uid  # Attribut Benutzeranmeldename
   .\veyon-cli config set LDAP/GroupMemberAttribute uniqueMember  # Attribut Gruppenmitglied
   .\veyon-cli config set LDAP/ComputerDisplayNameAttribute displayName  # Attribut Computeranzeigename
   .\veyon-cli config set LDAP/ComputerHostNameAttribute cn  # Attribut Computerhostname
   .\veyon-cli config set LDAP/ComputerHostNameAsFQDN false  # Hostnamen sind als vollqualifizierte Domainnamen gespeichert
   .\veyon-cli config set LDAP/ComputerMacAddressAttribute macAddress  # macAddress
   .\veyon-cli config set LDAP/LocationNameAttribute cn  # Attribute Standortname


.. figure:: /images/veyon-master-configuration-ldap-environment-settings.png
   :alt: :program:`Veyon Master` Konfiguration: LDAP Umgebungseinstellungen

   :program:`Veyon Master` Konfiguration: LDAP Umgebungseinstellungen

.. _school-windows-veyon-master-ldap-advanced-settings:

Erweiterte Einstellungen
~~~~~~~~~~~~~~~~~~~~~~~~

Dieser Abschnitt zeigt, wie Sie die erweiterten LDAP Einstellungen setzen müssen,
um relevante Benutzer, Gruppen und Computer zu identifizieren.
Die folgenden Einstellungen sind so gewählt, dass Standorte im :program:`Veyon Master` den Computerräumen von |UCSUAS| entsprechen:

.. code-block:: powershell
   :caption: Setzen der erweiterten LDAP-Einstellungen über die Veyon Kommandozeilen-Schnittstelle

   cd 'C:\Program Files\Veyon\'

   .\veyon-cli config set LDAP/UsersFilter '(|(ucsschoolRole=student*)(ucsschoolRole=teacher*))' # Filter für Benutzer
   .\veyon-cli config set LDAP/UserGroupsFilter '(objectClass=ucsschoolGroup)'  # Filter für Benutzergruppen
   .\veyon-cli config set LDAP/ComputersFilter '(objectClass=ucsschoolComputer)'  # Filter für Computer
   .\veyon-cli config set LDAP/QueryNestedUserGroups false  # Verschachtelte Benutzergruppen abfragen
   .\veyon-cli config set LDAP/IdentifyGroupMembersByNameAttribute false  # Identifizierung von Gruppenmitgliedern
   .\veyon-cli config set LDAP/ComputerGroupsFilter '(&(ucsschoolRole=computer_room:school:*)(!(cn=*all-windows-hosts*)))' # Filter für Computergruppen
   .\veyon-cli config set LDAP/ComputerLocationsByContainer false  # Computercontainer oder OUs
   .\veyon-cli config set LDAP/ComputerLocationsByAttribute false  # Attribut Standort in Computerobjekten

.. figure:: /images/veyon-master-configuration-ldap-advanced-settings.png
   :alt: :program:`Veyon Master` Konfiguration: LDAP Erweiterte Einstellungen

   :program:`Veyon Master` Konfiguration: LDAP Erweiterte Einstellungen

.. _school-windows-veyon-master-behavior-settings:

Verhaltenseinstellungen des :program:`Veyon Master`
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Dieser Abschnitt zeigt optionale empfohlene Einstellungen.
In Umgebungen mit vielen Computerräumen kann es sinnvoll sein, nur den Standort bzw. Computerraum anzuzeigen,
in welchem sich auch der aktuell genutzte Computer befindet.
Bei Umgebungen mit vielen Computerräumen kann es sonst unübersichtlich werden.
Die Einstellung ``HideLocalComputer`` verbirgt den eigenen Computer in der Darstellung.

.. code-block:: powershell
   :caption: Setzen der :program:`Veyon Master` Verhaltens-Einstellungen über die Veyon Kommandozeilen-Schnittstelle

   cd 'C:\Program Files\Veyon\'

   .\veyon-cli config set Master/ShowCurrentLocationOnly true  # Nur aktuellen Standort anzeigen
   .\veyon-cli config set Master/HideLocalComputer true  # Lokalen Computer ausblenden

.. figure:: /images/veyon-master-configuration-master-behavior.png
   :alt: :program:`Veyon Master` Konfiguration: Verhalten des :program:`Veyon Masters`

   :program:`Veyon Master` Konfiguration: Verhalten des :program:`Veyon Master`
