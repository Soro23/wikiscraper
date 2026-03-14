# WikiScraper

Extrae páginas de cualquier wiki (Wikipedia u otras), navega todos los enlaces internos, traduce el contenido al español con IA (Groq / Llama 3.3 70B) y exporta todo a MongoDB.

## Requisitos

- Python 3.9+
- Node.js 18+
- Cuenta en [MongoDB Atlas](https://cloud.mongodb.com) (gratis) o MongoDB local
- Cuenta en [Groq](https://console.groq.com) para la API key gratuita de traducción

## Instalación

### 1. Backend

```bash
cd backend

# Crear entorno virtual (recomendado)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
copy .env.example .env       # Windows
# cp .env.example .env       # Linux/Mac
# → Edita .env con tus credenciales de MongoDB y Groq
```

### 2. Frontend

```bash
cd frontend
npm install
```

## Arrancar la aplicación

Necesitas **dos terminales** abiertas a la vez:

**Terminal 1 — Backend:**
```bash
cd backend
venv\Scripts\activate   # si usas entorno virtual
python main.py
# → Servidor disponible en http://localhost:8000
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
# → Aplicación disponible en http://localhost:3000
```

Abre el navegador en **http://localhost:3000**

## Uso

1. Pega la URL de una wiki en el campo de texto, por ejemplo:
   - `https://en.wikipedia.org/wiki/Python_(programming_language)`
   - O escribe solo el nombre: `Python` (se añade la URL de Wikipedia automáticamente)
2. Elige el número máximo de páginas a extraer
3. Activa/desactiva la traducción al español
4. Pulsa **Iniciar extracción**
5. Observa el progreso en tiempo real: descubrimiento de enlaces → extracción → traducción
6. Ve a la pestaña **Páginas** para explorar los resultados
7. Usa **Exportar JSON** para descargar todos los datos

## API Endpoints

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | `/api/scrape` | Iniciar extracción (`url`, `max_pages`, `translate`) |
| GET | `/api/progress/{session_id}` | Progreso en tiempo real |
| GET | `/api/pages` | Listar todas las páginas extraídas |
| GET | `/api/categories` | Listar categorías |
| GET | `/api/export` | Exportar todo como JSON |
| DELETE | `/api/pages` | Limpiar la base de datos |

## Estructura del proyecto

```
wikiscraper/
├── backend/
│   ├── main.py           # Servidor FastAPI + endpoints
│   ├── scraper.py        # Descubrimiento de enlaces + extracción
│   ├── translator.py     # Traducción con Groq (Llama 3.3 70B)
│   ├── database.py       # Operaciones MongoDB
│   ├── config.py         # Variables de entorno
│   ├── requirements.txt
│   ├── .env              # Tus credenciales (no se sube a git)
│   └── .env.example      # Plantilla de variables
├── frontend/
│   ├── src/
│   │   ├── App.jsx       # Interfaz React
│   │   └── index.css     # Estilos
│   ├── package.json
│   └── vite.config.js
└── .gitignore
```

## Esquema MongoDB

### Colección `pages`
```json
{
  "url": "https://en.wikipedia.org/wiki/Python",
  "title": "Python (lenguaje de programación)",
  "content": "Contenido traducido al español...",
  "links": ["url1", "url2"],
  "categories": ["Lenguajes de programación"],
  "translated": true,
  "original_language": "en",
  "target_language": "es",
  "created_at": "2024-01-15T10:30:00Z"
}
```

## Tecnologías

- **FastAPI** · **PyMongo** · **BeautifulSoup** · **Groq SDK**
- **React** · **Vite** · **Axios**
- **MongoDB Atlas**
