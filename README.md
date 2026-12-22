# AI SQL & Python Code Generator

Turn a plain-English request into SQL, Microsoft SQL Server (T-SQL), or Python code. This Streamlit app sends the request to Google Gemini and displays its response for review. It never executes the generated code or connects to your SQL Server.

For example, choose **Microsoft SQL Server (T-SQL)** and try the following request.

> Using Orders(customer_id, total_amount), show the five customers who spent the most. Include each customer's total spending.

## Run locally

Use Python 3.11 or 3.12. From the project folder, run these commands in an Anaconda Prompt or terminal.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Register an account and sign in. You can use the account screens without an API key. SQLite stores accounts in a local, ignored file named `users.db`.

## Enable generation

Set `GEMINI_API_KEY` in the environment of the process that starts Streamlit. You can use this command instead of the second command above to enter the key privately without typing it into your shell history.

```sh
python -c "import os, getpass, subprocess, sys; os.environ['GEMINI_API_KEY']=getpass.getpass('Gemini key: '); subprocess.run([sys.executable,'-m','streamlit','run','app.py','--server.address','127.0.0.1'], check=True)"
```

The app uses the Google Gen AI SDK. The default model is `gemini-3.5-flash-lite`. Set `GEMINI_MODEL` to choose another model available to your account. Requests may use your paid quota. Only send data you can share with Google. Review the output before running it elsewhere.

## Accounts and administration

- Ordinary accounts always receive the user role. Passwords use PBKDF2-HMAC-SHA256 with a random salt and 600,000 iterations.
- Admin login is disabled by default. To enable the local admin panel, set `APP_ADMIN_PASSWORD` to a strong, unique secret in your process environment before launch. Log in as `admin` to view registered users. The app ignores old seeded administrator records.
- Back up an existing database privately before using it. A successful login upgrades an ordinary account from the previous password format. Keep the backup and database outside Git.
- The app reads environment variables directly. It does not automatically load a .env file. Never paste keys or passwords into the source.

## Scope

This is a local demonstration. Anyone who can access the app can register and use its configured Gemini quota. Keep it bound to localhost. Public hosting would require additional safeguards such as registration controls, rate limits and budget limits.

## Author

Akshara Vangari
