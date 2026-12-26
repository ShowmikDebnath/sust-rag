# Diagram sources

Source text for every design diagram (Chapter 3 figures). Keep only these text
files in Git; keep the exported images outside the repository.

| Figure | File | Tool | Caption |
|---|---|---|---|
| 3.1 | fig3_1_overview.mmd | Mermaid | Overview of the proposed system architecture |
| 3.2 | fig3_2_ingestion.mmd | Mermaid | Document ingestion and approval workflow |
| 3.3 | fig3_3_question_answering.mmd | Mermaid | Question answering workflow with query routing and verification |
| 3.4 | fig3_4_er_overview.mmd | Mermaid | Entity-relationship overview |
| 3.5 | fig3_5_er_documents.mmd | Mermaid | Documents and versions |
| 3.6 | fig3_6_er_academic.mmd | Mermaid | Academic records |
| 3.7 | fig3_7_er_users_activity.mmd | Mermaid | Users and activity |
| 3.8 | fig3_8_use_case.puml | PlantUML | Use-case diagram |
| 3.9 | fig3_9_seq_upload_review.mmd | Mermaid | Sequence diagram of document upload and review |
| 3.10 | fig3_10_seq_approval_indexing.mmd | Mermaid | Sequence diagram of version approval and indexing |
| 3.11 | fig3_11_seq_question_answering.mmd | Mermaid | Sequence diagram of question answering |
| 3.12 | fig3_12_state_version_lifecycle.mmd | Mermaid | State diagram of the document version life cycle |
| 3.13 | fig3_13_dfd_level0.mmd | Mermaid | Data-flow diagram, level 0 |
| 3.14 | fig3_14_dfd_level1.mmd | Mermaid | Data-flow diagram, level 1 |
| 3.15 | fig3_15_deployment.puml | PlantUML | Deployment diagram |

## Render

Mermaid (.mmd): paste into https://mermaid.live and export, or from the command line
(needs Node.js):

    npx @mermaid-js/mermaid-cli -i fig3_1_overview.mmd -o ../../../diagram-images/fig3_1.png -w 1800 -s 2 -b white

PlantUML (.puml): paste into https://www.plantuml.com/plantuml/uml and download
PNG or SVG.

If a Mermaid figure fails with a theme error, delete the first line that starts
with %%{init.

## Notes

- Figures show the full designed system, not only what is implemented.
- Vector storage is pgvector (replaces ChromaDB from the original proposal).
