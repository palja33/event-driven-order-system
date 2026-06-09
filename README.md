\# Event-Driven Inventory System



Ovaj projekat implementira distribuirani sistem za upravljanje porudžbinama i rezervaciju zaliha. Sistem se sastoji od dva nezavisna servisa koji komuniciraju asinhrono putem Kafka message brokera, osiguravajući slabu spregnutost (loose coupling) i visoku skalabilnost.



\## 🏗️ Arhitektura

Sistem prati \*Event-Driven\* arhitekturu gde su servisi povezani preko centralnog event-stream-a:







1\. \*\*Order API Service:\*\* Prima REST zahteve, validira ih Pydantic modelima i objavljuje `OrderCreated` događaj.

2\. \*\*Kafka:\*\* Služi kao centralni message broker za asinhronu komunikaciju.

3\. \*\*Inventory Processing Service:\*\* Konzumira događaje, proverava stanje zaliha u bazi i vrši rezervaciju (rezervisan/odbijen).



\## 🛠️ Tech Stack

\* \*\*Language:\*\* Python 3.11+

\* \*\*Framework:\*\* FastAPI

\* \*\*Event Streaming:\*\* Apache Kafka

\* \*\*Persistence:\*\* SQLAlchemy (SQLite in-memory)

\* \*\*Validation:\*\* Pydantic

\* \*\*Testing:\*\* Pytest (Unit \& Integration)

\* \*\*Containerization:\*\* Docker \& Docker Compose



\## 🌐 Mreža i Portovi

Sistem koristi sledeće mapiranje portova na lokalnoj mašini:



| Servis | Port (Host) | Port (Kontejner) | Namena |

| :--- | :--- | :--- | :--- |

| \*\*Order Service\*\* | `8000` | `8000` | REST API za porudžbine |

| \*\*Inventory Service\*\* | `8001` | `8001` | REST API za inventar |

| \*\*Kafka (Broker)\*\* | `9092` | `9092` | Interna komunikacija |

| \*\*Kafka (External)\*\* | `29092` | `29092` | Pristup sa host mašine |



\## 🚀 Kako pokrenuti

Projekat je potpuno dokerizovan. Za podizanje celog sistema, u korenu projekta izvršite:



```bash

docker-compose up --build

