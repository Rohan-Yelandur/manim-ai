# Backend Frameworks

Node.js: Runtime environment that lets you run javascript on a server. Node is engine actually compiles and executes the code, similar to how the Java Virtual Machine compiles and executes Java code. You would use a backend framework like Express to make building web apis easier, similar to how React is an abstraction on top of JavaScript that makes building UIs easier. Manim is Python, so I'd need to connect the python rendering to JavaScript.

Python frameworks can share code with the manim rendering, making the whole backend python.

Flask: Minimalist Python framework, older than FastAPI. Flask was built around the synchronous model (WSGI) and added async later.

FastAPI: Handles async natively (ASGI), and the app is mostly I/O.

WSGI: Web Service Gateway Interface. Synchronous.

ASGI: Asynchronous.

Gunicorn is an example server. It accepts connections, reads raw HTTP, and manages worker processes.
WSGI is the contract: "I'll call you with (environ, start_response), and you give me back a response."
Your Flask app is the WSGI application, a callable that honors that contract.

Gunicorn is synchronous. Uvicorn is asynchronous. These servers can have workers which are independent processes. This is important because state info should be in in a database or something external, not RAM.

# HTTP

Path params like /books/2 identify a specific resource.
Query params come after like /books/author=tolkien and modify how you view the resource or collection. E.g. filtering, sorting. Query params should be things that don't break the endpoint if they were removed, like if you removed the sorting query param the order would just be the default.