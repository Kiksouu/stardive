# Stardive avec ton IA locale, sans Mac et sans payer

Ce fork de [Stardive](https://github.com/DanielOu1208/stardive) ajoute **Local AI** : l'iPhone
envoie les captures d'écran à **ton PC** (Ollama) par **Tailscale**, au lieu d'un service payant.
L'app est compilée gratuitement par **GitHub Actions** (des Mac dans le cloud).

| Élément | Gratuit ? | Où ça tourne |
|---|---|---|
| Reconnaissance vocale | Oui, Apple Speech | Sur l'iPhone |
| IA qui décide les taps | Oui, Ollama | Sur ton PC |
| Liaison iPhone ↔ PC | Oui, Tailscale | Chiffrée de bout en bout |
| Compilation de l'app | Oui, GitHub Actions | Dépôt public |
| Signature / installation | Oui, compte Apple gratuit + SideStore | Ton PC puis l'iPhone |

> ⚠️ L'IA peut faire tout ce que ton doigt peut faire. Garde le compte à rebours activé
> (Réglages → Safety), reste à côté pendant qu'elle agit, et teste d'abord sur des apps
> sans risque (Calculatrice, Horloge, Réglages).

---

## Étape 0 — Ce qu'il te faut

- Un iPhone sous **iOS 27** (Réglages → Général → Informations → Version d'iOS).
- Ton PC Windows avec Ollama et Tailscale (déjà en place).
- Un **compte Apple gratuit** (ton identifiant Apple habituel marche, ou crée-en un dédié).
- Un **compte GitHub gratuit**.
- L'app gratuite **Apple Devices** du Microsoft Store (pilote USB pour l'iPhone).
- Un câble USB pour l'iPhone.

## Étape 1 — Le PC (déjà fait pour toi)

- Ollama est accessible depuis ton réseau Tailscale seulement, à l'adresse :
  `http://<nom-du-pc>.<ton-tailnet>.ts.net:8434` (le nom exact est dans l'app Tailscale, onglet Machines)
  (commande utilisée : `tailscale serve --bg --http 8434 http://127.0.0.1:11434`,
  à couper avec `tailscale serve --http=8434 off`).
- Le modèle conseillé est installé (voir le bilan du banc de test dans la conversation).
- Le PC doit être **allumé**, avec Ollama lancé, quand tu utilises Stardive.

Vérifier depuis le PC : `python tools/bench_local.py <modèle>` note un modèle sur 10 vrais écrans d'iPhone.

## Étape 2 — Compiler l'app (GitHub, gratuit)

1. Crée un dépôt **public** sur GitHub (gratuit et illimité pour les Mac de GitHub Actions).
2. Envoie ce dossier dessus (Claude peut le faire une fois que tu es connecté à GitHub).
3. Onglet **Actions** → **Build IPA** se lance tout seul (~15 min).
4. Le fichier `Stardive.ipa` apparaît dans **Releases → Latest build**.

Le second fichier, le runner (`iCTRLUITests-Runner.ipa`), se prend tel quel sur la
[release officielle](https://github.com/DanielOu1208/stardive/releases/latest).
Vérifie son empreinte avec le fichier `SHA256SUMS` de la même release :
`Get-FileHash iCTRLUITests-Runner.ipa -Algorithm SHA256`.

## Étape 3 — Préparer l'iPhone

1. Branche l'iPhone au PC, ouvre **Apple Devices**, touche **Se fier** sur l'iPhone.
2. Active le **mode développeur** : Réglages → Confidentialité et sécurité → Mode développeur.
   L'iPhone redémarre ; confirme « Activer ». Ça ne casse rien et se désactive quand tu veux.
3. Installe **Tailscale** depuis l'App Store sur l'iPhone et connecte-toi avec le même compte que sur le PC.

## Étape 4 — Installer les deux apps (SideStore, gratuit)

SideStore signe les apps avec ton compte Apple gratuit et les renouvelle tous les 7 jours depuis l'iPhone.

1. Suis l'installation officielle : <https://docs.sidestore.io/docs/installation/prerequisites>
   (sous Windows, avec iloader ; tu tapes toi-même ton identifiant Apple dans l'outil officiel).
2. Dans SideStore → **My Apps** → **+**, ajoute `Stardive.ipa`, puis `iCTRLUITests-Runner.ipa`.
3. Si iOS dit « développeur non approuvé » : Réglages → Général → VPN et gestion de l'appareil → approuver.

Avec un compte gratuit tu as **3 apps** : SideStore + Stardive + le runner. C'est pile assez.

## Étape 5 — Lancer le runner (après chaque redémarrage de l'iPhone)

Le runner a besoin d'une « image disque développeur » montée par un ordinateur.
Sur Mac c'est Xcode ; ici c'est le script fourni :

```powershell
powershell -ExecutionPolicy Bypass -File tools\windows\preparer-runner.ps1
```

Puis sur l'iPhone, ouvre **iCTRLUITests-Runner** (pas d'écran : un bandeau « Automation Running »
apparaît) et autorise ses notifications. Tu peux débrancher le câble.

## Étape 6 — Régler Stardive

1. Stardive → ⚙️ → **Local AI** → active **Use Local AI for actions**.
2. Adresse : `http://<nom-du-pc>.<ton-tailnet>.ts.net:8434` (le nom exact est dans l'app Tailscale, onglet Machines) → **Test Connection** → choisis le modèle.
3. **Voice input** : *Apple Speech* (gratuit, sur l'iPhone). Pas besoin de clé OpenRouter ni Soniox.
4. Touche **Talk**, autorise le micro, puis **appui long** sur la notification d'appairage du runner → **Allow**.
5. Dis par exemple « Ouvre les réglages et active le mode avion ».

Parle en **français** : Stardive écoute dans la langue choisie sous Réglages → Langue
(français par défaut sur un iPhone en français), l'IA comprend les ordres en français et
te répond en français. Les commandes rapides marchent aussi : « arrête », « accueil »,
« descends », « remonte ». L'interface de l'app est traduite.

## En cas de problème

| Symptôme | Solution |
|---|---|
| « Couldn't reach the computer » | PC allumé ? Ollama lancé ? Tailscale connecté sur les deux ? |
| Le runner ne répond pas | L'iPhone a redémarré : refais l'étape 5. |
| Apps qui ne s'ouvrent plus | Signature de 7 jours expirée : ouvre SideStore → Refresh All. |
| Mauvais taps | Essaie un autre modèle dans Local AI, ou des phrases plus simples. |
| Premier ordre très lent | Normal : le PC charge le modèle en mémoire (quelques secondes). |

## Sécurité

- Aucune donnée ne sort de tes appareils : iPhone → Tailscale (chiffré) → ton PC.
- Le runner donne le contrôle total du téléphone à qui a la clé d'appairage : n'accepte
  que les demandes que tu as lancées toi-même.
- Pour tout couper : arrête le runner (notification), et `tailscale serve --http=8434 off` sur le PC.
