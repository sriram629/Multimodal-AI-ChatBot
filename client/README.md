# Chatbot frontend

The frontend is a React 19 and TypeScript app built with Vite.

From this directory, install dependencies and start local development:

~~~
npm ci
npm run dev
~~~

Set VITE_API_URL, VITE_GOOGLE_CLIENT_ID, and VITE_GITHUB_CLIENT_ID in the local .env file. OAuth client secrets belong in the backend environment only.

Run npm run build to create the production bundle. Run npm run lint for ESLint checks.

See the repository [README](../README.md) for backend setup, provider configuration, document and image features, and deployment instructions.
