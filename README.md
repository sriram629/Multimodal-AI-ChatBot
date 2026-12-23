# Multimodal AI Chatbot

A React and FastAPI chat app with saved conversations, streamed answers, document retrieval, image understanding, live web search, and image generation.

## Features

- Gemini handles normal text and image requests. If it fails before sending text, text requests can fall back to OpenRouter Free when configured and then Cloudflare Workers AI. Image requests use Cloudflare as the vision fallback.
- Live questions use a web-search function. Exact Bitcoin and Ethereum spot-price questions use Coinbase. General search combines Serper results, when configured, with DuckDuckGo.
- The assistant chooses prose, steps, tables, code, math, diagrams, or charts based on the question. Mermaid diagrams and xychart charts render in the client after the response finishes streaming.
- Text-based PDFs and UTF-8 TXT, Markdown, Python, and JavaScript files are stored in MongoDB. Retrieved excerpts are selected by keyword matching.
- Image generation tries Cloudflare FLUX and then AI Horde.
- WebSockets stream replies and status updates. Conversations are saved in MongoDB.

Document retrieval is keyword-based. PINECONE_API_KEY, EMBEDDING_MODEL_URL, and HF_API_KEY are not used by the current retrieval code. Scanned PDFs require OCR, which is not included. Uploads are limited to 2 MB and extracted text to 200,000 characters.

## Response formatting

The model is asked to keep simple answers short, use tables for comparisons, provide complete language-labelled code when asked, and use Mermaid for useful diagrams. Charts must use numbers from the conversation, an uploaded file, or a verified tool result. The assistant should say when it lacks data.

The client renders Markdown tables, code, math, links, images, and Mermaid blocks. Extracted PDF text includes page markers so document answers can refer to a filename and page.

## Local setup

Requirements are Python 3.11, Node.js 20.19+ or 22.12+, and a reachable MongoDB instance.

### Backend

~~~
cd server
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
~~~

On Windows Command Prompt, activate with venv\Scripts\activate. In PowerShell, use .\venv\Scripts\Activate.ps1.

Create server/.env:

~~~dotenv
MONGO_URI=mongodb+srv://USER:PASSWORD@YOUR_CLUSTER.mongodb.net/?retryWrites=true&w=majority
SECRET_KEY=REPLACE_WITH_A_LONG_RANDOM_SECRET
ALGORITHM=HS256
FRONTEND_URL=http://localhost:5173

GOOGLE_API_KEY=YOUR_GEMINI_API_KEY
CLOUDFLARE_ACCOUNT_ID=YOUR_CLOUDFLARE_ACCOUNT_ID
CLOUDFLARE_API_TOKEN=YOUR_CLOUDFLARE_API_TOKEN

OPENROUTER_API_KEY=YOUR_OPENROUTER_API_KEY
SERPER_API_KEY=YOUR_SERPER_API_KEY

EMAILJS_SERVICE_ID=YOUR_EMAILJS_SERVICE_ID
EMAILJS_TEMPLATE_ID=YOUR_EMAILJS_TEMPLATE_ID
EMAILJS_PUBLIC_KEY=YOUR_EMAILJS_PUBLIC_KEY
EMAILJS_PRIVATE_KEY=YOUR_EMAILJS_PRIVATE_KEY
GITHUB_CLIENT_ID=YOUR_GITHUB_CLIENT_ID
GITHUB_CLIENT_SECRET=YOUR_GITHUB_CLIENT_SECRET
~~~

MONGO_URI, SECRET_KEY, and GOOGLE_API_KEY are required for the usual app configuration. Cloudflare settings enable its fallback and image generation. Serper is optional because DuckDuckGo search is also used. TITLE_MODEL can override the model used for chat titles.

Accounts and chats are stored in MongoDB database ai_chatbot_db. Retrieved document text uses the existing ai_chat_db.vector_storage collection. The MongoDB user needs access to both databases.

### Frontend

In a second terminal:

~~~
cd client
npm ci
~~~

Create client/.env:

~~~dotenv
VITE_API_URL=http://127.0.0.1:8000
VITE_GOOGLE_CLIENT_ID=YOUR_GOOGLE_CLIENT_ID
VITE_GITHUB_CLIENT_ID=YOUR_GITHUB_CLIENT_ID
~~~

Frontend OAuth IDs are public values. Keep provider secrets in server/.env. Google needs the local origin http://localhost:5173 and redirect http://localhost:5173/login in its OAuth settings. GitHub's OAuth callback must match the current frontend URL. A separate development OAuth app can keep local and deployed callbacks distinct.

### Run

From server/ with the virtual environment active:

~~~
uvicorn main:app --reload --reload-dir app --host 127.0.0.1 --port 8000
~~~

From client/ in another terminal:

~~~
npm run dev
~~~

Open http://localhost:5173. API documentation is at http://127.0.0.1:8000/docs.

## Deployment

Build the frontend with npm ci && npm run build. Set VITE_API_URL and the frontend OAuth IDs in the frontend build environment. Vite embeds VITE_ values into browser assets, so do not put secrets there.

Start the backend with uvicorn main:app --host 0.0.0.0 --port $PORT, or deploy the included backend Dockerfile. Configure backend environment variables and set FRONTEND_URL to the deployed frontend origin. Multiple allowed origins can be comma-separated.

GET /health checks MongoDB and returns 503 when its ping fails. The GitHub Actions database-health workflow checks the deployed backend. A failed workflow can also mean the endpoint returned a rate-limit response such as HTTP 429. Inspect the workflow log before concluding MongoDB is unavailable.

## Validation

From client/:

~~~
npm run build
npm run lint
~~~

From `server/` with its virtual environment active:

~~~
python -m unittest discover -s tests
~~~

Live provider calls, OAuth callbacks, and deployed database access require valid account settings and should be checked separately.

## Main files

~~~
client/src/components/ChatMessage.tsx  Markdown and response rendering
client/src/components/MermaidBlock.tsx Mermaid diagram and chart renderer
client/src/pages/Login.tsx             Frontend OAuth entry points
server/app/chat.py                     Chat flow, function calls, and fallbacks
server/app/rag.py                      Document storage and keyword retrieval
server/app/tools.py                    Search, live prices, and image generation
server/app/utils.py                    Upload validation and PDF/text extraction
server/main.py                         FastAPI startup, routes, and health check
~~~

## License

No standalone license file is included. Contact the maintainer for reuse terms.

## Links

- Live demo: https://ai-chatbot-frontend-yq89.onrender.com/
- Repository: https://github.com/sriram629/Multimodal-AI-ChatBot
