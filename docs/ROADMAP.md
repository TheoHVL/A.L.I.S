# Roadmap d'A.L.I.S.

**A.L.I.S.** (Agent Local d'Intégration et de Synthèse) : un assistant 100 % local (Ollama sur une RTX 4070), piloté par FastAPI et LangGraph, avec une interface React. Construit à deux, en 8 phases.

> Ce fichier remplace `doc/roadmap.pdf` (version du 25/10/2026). Il se modifie par PR, comme le code : cocher une tâche, recaler une date ou ajouter une décision, c'est un commit.

**État au 18/12/2026 :** phase 1 terminée, phases 2 et 3 presque finies (PR en attente), environ 20 % du projet. Phase 4 en retard d'environ 3 semaines : **dates des phases 4 à 8 à recaler le 20/01/2027**.

## Les 8 phases

Les dates supposaient environ 6 h par semaine chacun, sans pause. Les examens et les vacances les décalent : on les recale quand on connaît notre vitesse réelle.

| # | Phase | Dates prévues | Pilote | État | Fini quand |
|---|---|---|---|---|---|
| 1 | Mise en place | 25/10 → 1/11 | Théo | ✅ Terminée | La page affiche « ok » et la CI est verte |
| 2 | Premier chat local | 2/11 → 15/11 | À deux | 🟡 90 % | Le modèle local répond dans le navigateur |
| 3 | Streaming | 16/11 → 29/11 | Théo | 🟡 80 % | Le texte s'affiche mot à mot, Stop arrête le GPU |
| 4 | Agent et outils | 30/11 → 20/12 | Ethan | ⬜ À recaler | L'agent appelle un outil au lieu d'inventer |
| 5 | Mémoire | 21/12 → 17/1 | Ethan | ⬜ À recaler | Une info survit au redémarrage, le RAG cite sa source |
| 6 | Sous-agents | 18/1 → 7/2 | Ethan | ⬜ À recaler | Le superviseur confie chaque demande au bon spécialiste |
| 7 | MCP Gmail | 8/2 → 28/2 | Théo | ⬜ À recaler | Résumé des mails, brouillon créé après validation |
| 8 | Serveur MCP DaVinci | 1/3 → 28/3 | Ethan | ⬜ À recaler | Une phrase crée un marqueur dans Resolve |

Comment l'avancement est compté : chaque phase pèse selon sa durée prévue (155 jours au total).

### Phase 1 — Mise en place ✅

- [x] Dépôt créé, `main` protégée, l'autre membre invité
- [ ] Tableau GitHub Projects (À faire, En cours, En revue, Fait)
- [x] `backend/` avec uv et FastAPI : `GET /health` renvoie `{"status": "ok"}`, avec son test pytest (PR 1)
- [x] `frontend/` avec Vite (React + TypeScript) : une page qui appelle `/health` (PR 2)
- [x] CI : Ruff, pytest et `npm run build` à chaque PR (PR 5)
- [x] Chacun a installé Ollama et discuté avec un modèle (`ollama run`)
- [x] Notes de la phase : `docs/notes-phase-1.md` (PR 3)

**Fini quand :** chacun clone le dépôt, lance le back et le front, et la page affiche « ok ».
**Nouveau :** Git à deux, Node et npm, le principe d'une API HTTP.

### Phase 2 — Premier chat local 🟡

- [x] `POST /chat` : reçoit un message, appelle Ollama, renvoie la réponse entière (PR 4)
- [x] Historique gardé côté back, limité aux 20 derniers messages envoyés au modèle (PR 4)
- [x] Erreur 503 quand Ollama est arrêté, avec son test (PR 4)
- [ ] Page React : zone de texte, bouton, liste des messages, affichage des erreurs (**PR 7, en attente de review**)
- [ ] Notes de la phase : `docs/notes-phase-2.md` (sur la branche de la PR 7)

**Fini quand :** une question tapée dans le navigateur reçoit une réponse du modèle local, et la suivante tient compte de la précédente.
**Nouveau :** React (composants, `useState`), `fetch`, les rôles des messages d'un LLM (system, user, assistant).

### Phase 3 — Le streaming 🟡

- [ ] `POST /chat/stream` en SSE, avec ses tests (**PR 6, approuvée, à fusionner**)
- [x] `docs/evenements-sse.md` : les événements (token, etape, erreur, fin) et leurs champs
- [ ] Front : lecture du flux avec `fetch`, affichage mot à mot, bouton Stop (branche `feat/chat-stream-front`, PR à ouvrir)
- [x] Stop vérifié sur le GPU : activité de 98 % à 0 % en 2 s (6/12)
- [ ] Notes de la phase : `docs/notes-phase-3.md` (branche `docs/notes-phase-3`, PR à ouvrir)

**Fini quand :** le texte s'affiche mot à mot, et Stop arrête vraiment la génération.
**Nouveau :** async et await en Python, générateurs asynchrones, flux côté navigateur.

### Phase 4 — Un agent avec des outils

- [ ] Réécrire le chat comme un graphe LangGraph : un nœud « modèle », un nœud « outils », une boucle entre les deux tant que le modèle demande un outil (schéma ReAct)
- [ ] Deux ou trois outils simples et sans risque : date et heure, lecture d'un fichier de `data/`, calcul
- [ ] Conversations enregistrées avec un checkpointer SQLite : elles survivent au redémarrage
- [ ] Le front affiche les étapes (« appelle l'outil date… »)

**Fini quand :** à « quel jour serons-nous dans 17 jours ? », l'agent appelle l'outil au lieu d'inventer, et l'interface le montre.
**Nouveau :** l'appel d'outils (function calling), un graphe d'états, ce qu'est techniquement un agent.

### Phase 5 — La mémoire

- [ ] **Memory Bank** : quelques fichiers Markdown courts et stables (`profil.md`, `projets.md`, `decisions.md`), chargés à chaque fois dans le prompt système. L'agent propose une modification, écrite seulement après validation dans l'interface
- [ ] **RAG** : documents découpés en morceaux, vectorisés par un modèle d'embeddings servi par Ollama, rangés dans Chroma
- [ ] Outil `chercher_dans_mes_documents` : renvoie les passages les plus proches, avec leur fichier d'origine

**Fini quand :** une information donnée lundi est retrouvée jeudi après redémarrage, et sur une dizaine de questions dont on connaît la réponse, l'agent cite le bon fichier.
**Nouveau :** embeddings, similarité cosinus, découpage en morceaux (chunking), base vectorielle.

### Phase 6 — Les sous-agents

- [ ] Un superviseur lit la demande et la confie à un spécialiste : planning, mails, montage
- [ ] Chaque spécialiste utilise le même modèle, avec son propre prompt et ses propres outils
- [ ] Un spécialiste reçoit seulement ce dont il a besoin, pas toute la conversation
- [ ] Une vingtaine de demandes écrites à l'avance pour évaluer le routage

**Fini quand :** le superviseur choisit le bon spécialiste sur la liste de test, et on sait expliquer celles qu'il rate.
**Nouveau :** sous-graphes LangGraph, routage, évaluation simple.

### Phase 7 — MCP Gmail

- [ ] Comprendre MCP : un serveur expose des outils, le backend est le client qui les donne à l'agent (`langchain-mcp-adapters`)
- [ ] Notre propre petit serveur Gmail (SDK Python officiel), limité à trois outils : chercher, lire, créer un brouillon
- [ ] Aucun outil d'envoi ; la création d'un brouillon attend une validation dans l'interface (`interrupt` de LangGraph)

**Fini quand :** « résume mes mails non lus » fonctionne, et un brouillon n'est créé qu'après un clic.
**À savoir :** l'accès Gmail passe par un projet Google Cloud et OAuth ; en mode « Test », le jeton expire environ tous les 7 jours.

### Phase 8 — Le serveur MCP DaVinci

- [ ] Serveur MCP en Python (FastMCP) qui pilote DaVinci Resolve par son API de script (version Studio, « script externe : local » dans les préférences)
- [ ] D'abord en lecture seule (projet, timelines, durées, marqueurs), puis des actions réversibles (ajouter un marqueur, créer une timeline). Ni rendu ni suppression au début
- [ ] Tester le serveur seul avec MCP Inspector avant de le brancher à l'agent
- [ ] Des outils de haut niveau, propres au montage (par exemple préparer la timeline d'une review de VOD)
- [ ] Mesurer la VRAM avec Resolve ouvert et le modèle chargé

**Fini quand :** « ajoute un marqueur rouge à 1:23 nommé zoom » crée le marqueur dans Resolve.
**Nouveau :** écrire un serveur MCP, l'API de script de Resolve.

## Décisions prises

Le détail de chaque décision va dans `docs/decisions/`, un fichier par choix.

| Date | Décision | Pourquoi |
|---|---|---|
| 23/10/2026 | Nom : A.L.I.S. (dépôt et paquet Python `alis`) | Se prononce « Alice » ; rappelle le local et l'intégration (MCP) |
| 23/10/2026 | Vite plutôt que Next.js | Next.js ferait double emploi avec FastAPI côté serveur |
| 23/10/2026 | LangGraph plutôt que CrewAI | Un seul framework, et un graphe qu'on dessine soi-même, donc qu'on sait expliquer |
| 8/11/2026 | Identifiants en anglais, messages vides refusés, 4 000 caractères maximum | Dépôt public ; validation par Pydantic |

## Travailler à deux

- **Un monorepo**, `backend/` et `frontend/`, une seule CI.
- **`main` protégée** : une tâche = une branche `feat/...` = une PR, relue et approuvée par l'autre. Chacun lit tout le code de l'autre.
- **Les tâches** vivent dans GitHub Issues, une issue = une chose vérifiable en une ou deux séances.
- **Aucun secret versionné** : `.env` et jetons Google hors Git, `.env.example` versionné.
- **Le contrat d'abord** : le front et le back ne se parlent qu'à travers l'API. Les modèles Pydantic sont le contrat ; `openapi-typescript` en génère les types du front. Les événements SSE en font partie (`docs/evenements-sse.md`).
- **Sans le GPU d'Ethan** : en développement, un petit modèle (1 à 4 milliards de paramètres) réglé dans `.env` ; les tests n'appellent jamais de vrai modèle (`GenericFakeChatModel`).
- **Un point de 15 minutes par semaine** : ce qui est fini, ce qui bloque, les issues de la semaine.

| | Ethan | Théo |
|---|---|---|
| Domaine | « Le cerveau » : tout ce qui touche au modèle | « Le corps » : ce qui transporte et affiche |
| Phases pilotées | Agent, mémoire et RAG, sous-agents, MCP DaVinci | Mise en place et CI, streaming, front React, MCP Gmail |

## Outils

| Côté | Outil | Rôle |
|---|---|---|
| Python | uv | Environnement et dépendances verrouillées (`uv.lock`) |
| Python | Ruff | Lint et formatage |
| Python | pytest | Tests |
| Front | Node LTS, Vite, TypeScript | Le projet React |
| Front | ESLint, Prettier | Lint et formatage |
| Les deux | GitHub Actions | À chaque PR : Ruff, pytest, build du front. Une PR rouge ne se fusionne pas |

## Points de vigilance

### Le streaming SSE

- `EventSource` ne fait que des GET : le chat utilise `fetch` et lit le flux.
- Un événement peut arriver coupé en deux : accumuler dans un tampon, ne traiter que les blocs terminés par une ligne vide.
- Ne jamais bloquer la boucle asynchrone : `AsyncClient` d'Ollama, puis `astream` avec LangGraph.
- Une erreur au milieu du flux voyage comme un événement `erreur` (le code HTTP 200 est déjà parti).
- Stop doit arrêter le GPU, pas seulement l'affichage.
- Avec LangGraph : `stream_mode=["messages", "updates"]` donne les tokens et la fin de chaque nœud.

### Le contexte et la VRAM (12 Go)

- Un modèle de 7 à 8 milliards de paramètres en Q4_K_M (~5 Go) laisse de la place pour 16k à 32k tokens de contexte. Un seul modèle pour tous les agents.
- **Troncature silencieuse** : fixer toujours `num_ctx`, sinon Ollama coupe le début du contexte sans erreur.
- `ollama ps` doit afficher « 100% GPU ».
- Réglages utiles : `OLLAMA_FLASH_ATTENTION=1` et `OLLAMA_KV_CACHE_TYPE=q8_0` (cache KV sur 8 bits), `OLLAMA_NUM_PARALLEL=1`, `keep_alive` à 0 pour libérer la carte.

Budget de contexte proposé pour 16k tokens :

| Partie | Budget | Si ça dépasse |
|---|---|---|
| Prompt système et Memory Bank | 2k | Raccourcir la Memory Bank |
| Passages du RAG | 4k | Moins de passages ou plus courts |
| Historique | 6k | Garder les derniers messages et résumer le reste |
| Résultats d'outils | 2k | Tronquer ou résumer avant de les donner à l'agent |
| Réponse | 2k | Demander une réponse plus courte |

- Les sous-agents reçoivent une consigne courte et rendent un résultat court.
- Le début du prompt ne bouge pas (prompt système et Memory Bank en tête, toujours dans le même ordre) : Ollama le réutilise et répond plus vite.
- DaVinci Resolve partage la carte : mesurer la VRAM en phase 8 (rien d'ouvert, Resolve seul, Resolve et le modèle, pendant un rendu).

## Apprendre en construisant

Pour chaque notion nouvelle : le tutoriel officiel jusqu'au point dont la phase a besoin, puis on construit. Quelques lignes de notes dans `docs/notes-phase-N.md` : ce sont nos réponses d'entretien. On écrit le code nous-mêmes.

| Phase | Ressource | Pour comprendre |
|---|---|---|
| 1 | Pro Git (fr), GitHub flow | Branches, PR, revue, fusion |
| 1 | Documentation uv, tutoriel FastAPI, guide Vite, GitHub Actions | Le socle du projet |
| 2 | Guide JavaScript du MDN, manuel TypeScript, react.dev/learn | Le front |
| 2 | Bibliothèque Python d'Ollama, cours LLM de Hugging Face | Appeler le modèle, ce qui se passe dedans |
| 3 | SSE et API Streams sur le MDN, async dans FastAPI | Le streaming |
| 4 | Introduction to LangGraph (LangChain Academy), documentation LangGraph, appel d'outils avec Ollama | L'agent |
| 5 | Embeddings avec Ollama, documentation Chroma, cookbook Hugging Face | Le RAG |
| 6 | Systèmes multi-agents dans LangGraph | Superviseur et sous-graphes |
| 7 | modelcontextprotocol.io, SDK Python MCP, langchain-mcp-adapters, API Gmail, human-in-the-loop LangGraph | MCP et validation |
| 8 | MCP Inspector, README de script de Resolve | Le serveur DaVinci |

## Questions ouvertes

- [ ] Le rythme de chacun : heures par semaine, créneau commun pour le point hebdomadaire.
- [ ] Les données de chacun : une instance et un dossier `data/` par personne ?
- [ ] Le compte Gmail lu en phase 7.
- [ ] À la fin : licence (MIT par exemple), README soigné, courte vidéo de démonstration.
