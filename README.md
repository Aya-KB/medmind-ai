 🩺 MedMind IA – Assistant Médical Intelligent

 1. Présentation du projet

MedMind IA est une plateforme intelligente d'assistance médicale qui facilite l'accès à l'information et accompagne les utilisateurs dans leur orientation médicale grâce à l'intelligence artificielle.

L'application centralise plusieurs fonctionnalités au sein d'une interface unique : recherche documentaire médicale, triage, orientation vers des spécialités médicales, analyse d'images et documents médicaux, ainsi que transcription vocale.

Elle intègre un système RAG (Retrieval-Augmented Generation) permettant de générer des réponses à partir de documents médicaux et de fournir des références pour renforcer leur fiabilité.

 ⚠️ MedMind IA est un outil d'assistance et d'orientation. Il ne remplace pas un médecin et ne fournit pas de diagnostic médical définitif.

✨ Fonctionnalités principales

- 💬 Assistant médical intelligent : poser des questions en langage naturel et obtenir des réponses contextualisées.
- 📚 Recherche documentaire avec RAG : rechercher des informations dans une base documentaire médicale et afficher les sources utilisées.
- 🚨 Détection des urgences : identifier les signes d'alerte et orienter l'utilisateur vers une prise en charge adaptée.
- 🏥 Triage et orientation médicale : accompagner l'utilisateur vers une spécialité médicale appropriée.
- 📷 Analyse d'images et de documents : analyser des ordonnances, des résultats de laboratoire et d'autres documents médicaux.
- 🎙️ Transcription vocale : convertir la parole en texte pour faciliter l'interaction.
- 💊 Informations sur les médicaments : consulter des informations provenant de la base BDPM et de sources complémentaires.


2.Aperçu de l'application Interface principale

1. Page d'accueil
<img width="917" height="407" alt="image" src="https://github.com/user-attachments/assets/c26587da-55da-4f53-9aba-0894da421e42" />

2. Interface du Plateforme
<img width="952" height="423" alt="image" src="https://github.com/user-attachments/assets/ea7251e4-5968-41d6-9f4a-97f98b33ca97" />

 3. Assistant médical
<img width="951" height="425" alt="image" src="https://github.com/user-attachments/assets/e6e90f1b-d287-42ef-b40d-59bfdefc4bec" />


 🏗️ Architecture du projet

MedMind IA repose sur une architecture composée de plusieurs couches :

1. Frontend : interface utilisateur développée avec React et Vite.
2. Backend : API développée avec FastAPI et Uvicorn.
3. Orchestration : LangGraph organise les différentes étapes du traitement.
4. Intelligence artificielle : intégration de modèles de langage, de vision et de transcription.
5. Base documentaire : ChromaDB et FastEmbed pour l'indexation et la recherche sémantique.
6. Bases de données et services externes : SQLite, BDPM et API MedlinePlus.

🧠 Modèles et technologies d'IA

| Composant | Technologie / Modèle | Utilisation |
|---|---|---|
| LLM | GPT-OSS-120B via Groq | Génération et traitement du texte |
| Vision | Qwen via Groq | Analyse des images et documents |
| Transcription vocale | Whisper Large V3 | Conversion de la parole en texte |
| Embeddings | Multilingual MiniLM L12 v2 | Transformation du texte en vecteurs |
| Recherche vectorielle | ChromaDB | Recherche des passages pertinents |
| Orchestration | LangGraph | Coordination des traitements |


🛠️ Technologies utilisées

Frontend :
- React
- Vite

Backend :
- Python
- FastAPI
- Uvicorn

Intelligence artificielle et données :
- LangGraph
- Groq API
- FastEmbed
- ChromaDB
- SQLite
- PyPDF

Déploiement et communication :
- GitHub
- Vercel
- Cloudflare Tunnel


🔎 Fonctionnement du système RAG

Le système RAG permet de produire des réponses fondées sur des documents médicaux.

Le processus se déroule en plusieurs étapes :

1. Extraction du texte des documents PDF.
2. Découpage du texte en segments (*chunking*).
3. Génération des embeddings avec Multilingual MiniLM.
4. Indexation des segments dans ChromaDB.
5. Recherche des 8 passages les plus pertinents.
6. Filtrage des résultats selon leur pertinence.
7. Génération d'une réponse contextualisée par le LLM.
8. Vérification des citations et des informations fournies.

🔐 Sécurité et fiabilité

MedMind IA intègre plusieurs mécanismes visant à améliorer la sécurité et la fiabilité :

- Authentification des utilisateurs.
- Validation des entrées.
- Détection des signes d'urgence.
- Réponses fondées sur des sources documentaires.
- Vérification des citations et des informations.
- Protection des clés API avec des variables d'environnement.



 🎯 Objectifs du projet

- Faciliter l'accès à l'information médicale.
- Centraliser plusieurs fonctionnalités médicales dans une seule plateforme.
- Réduire le temps consacré à la recherche documentaire.
- Exploiter l'intelligence artificielle pour améliorer l'expérience utilisateur.
- Favoriser une orientation médicale plus accessible.

