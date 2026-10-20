# Cookie Setup Guide

Clay's internal API authenticates with the session cookie your browser already has. You do not need a token or an OAuth app. Rex reuses your existing browser session.

---

## Step 1: Log in to Clay

Go to [app.clay.com](https://app.clay.com) and log in normally.

---

## Step 2: Open DevTools

Press **F12** (Windows/Linux) or **Cmd + Option + I** (Mac) to open Chrome DevTools.

---

## Step 3: Find the session cookie

**Option A: Application tab (easiest)**

1. Click the **Application** tab in DevTools
2. In the left sidebar, expand **Storage**, then **Cookies**
3. Click **`https://api.clay.com`**. If it is not listed, use the Network method below.
4. In the cookie list, find the row named **`__Host-claysession`** (two leading underscores)
5. Copy the full value from the **Value** column

**Option B: Network tab**

1. Click the **Network** tab in DevTools
2. Refresh the page or click anything in Clay
3. Click any request to `api.clay.com`
4. Open the **Headers** tab and find **Request Headers**
5. Find the `Cookie:` header
6. Find `__Host-claysession=...` and copy only its value, after `=` and before the next `;`. Do not include the name or `=`.

---

## Step 4: Create `clay-session.json`

In the same directory as `clay_client.py`, create a file called `clay-session.json`:

```json
{
  "claysession": "s%3Ayour-full-cookie-value-here..."
}
```

The value typically starts with `s%3A` (URL-encoded `s:`).

Keep the JSON key **`claysession`** as shown. Rex sends its value to Clay under the
cookie name **`__Host-claysession`**. Existing session files remain compatible.

The campaign, workspace-cost and plugin clients also accept this value through
`CLAY_SESSION`; set only the value, without the cookie name.

If an older Rex checkout returns **401 "You must be logged in"** even with a valid
cookie, update Rex with `git pull` and restart any running Rex plugin server or
browser helper. Older versions send the obsolete cookie name `claysession`.
Renaming the JSON key alone does not fix that.

---

## How long it lasts

The session cookie expires after a few weeks. When requests start returning 401 errors, repeat Steps 2 to 4 to refresh it.

---

## Security note

`clay-session.json` is listed in `.gitignore`. **Never commit it to a repository.**
