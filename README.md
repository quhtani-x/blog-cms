# Blog CMS

A blog / mini cms made with Flask + SQLite. Authors register and log in to
write posts, and anyone can read them and leave comments. Each author can only
delete their own posts.

## features

- author accounts with hashed passwords
- create / view / delete posts
- public comments on each post
- clean server-rendered UI with templates
- everything stored in sqlite

## run

```bash
pip install flask
python app.py
```

open http://127.0.0.1:5000 , register an account and hit "new post".

tags: python, flask, backend, sqlite, auth

wanted to build a proper multi-page site with login and a database, not just an api.
