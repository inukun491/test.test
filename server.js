const express = require('express');
const cors = require('cors');
const fs = require('fs').promises;
const app = express();
const PORT = 8000;

app.use(cors());
app.use(express.json());

let db = {
  news: [],
  comments: [],
  users: []
};

// Загружаем данные
async function loadData() {
  try {
    const data = await fs.readFile('db.json', 'utf8');
    db = JSON.parse(data);
    console.log('✅ Database loaded');
  } catch (err) {
    console.log('⚠️  Using default data');
    db = {
      users: [
        { id: 1, name: "Admin", email: "admin@example.com", is_verified: true, is_admin: true },
        { id: 2, name: "Author", email: "author@example.com", is_verified: true, is_admin: false },
        { id: 3, name: "User", email: "user@example.com", is_verified: false, is_admin: false }
      ],
      news: [
        {
          id: 1,
          title: "React 19 Released",
          content: "New React version with amazing features.",
          author_id: 2,
          publication_date: new Date().toISOString()
        },
        {
          id: 2,
          title: "FastAPI 1.0",
          content: "FastAPI reaches major milestone.",
          author_id: 1,
          publication_date: new Date().toISOString()
        }
      ],
      comments: [
        {
          id: 1,
          text: "Awesome news!",
          news_id: 1,
          author_id: 3,
          created_at: new Date().toISOString()
        }
      ]
    };
  }
}

// Обогащаем данные авторами
function enrichData() {
  db.news = db.news.map(news => ({
    ...news,
    author: db.users.find(u => u.id === news.author_id) || db.users[0]
  }));
  
  db.comments = db.comments.map(comment => ({
    ...comment,
    author: db.users.find(u => u.id === comment.author_id) || db.users[2]
  }));
}

// API Endpoints
app.get('/', (req, res) => {
  res.json({
    message: 'News Portal API',
    endpoints: [
      'GET /api/news',
      'GET /api/news/:id',
      'POST /api/news',
      'GET /api/comments?news_id=:id',
      'POST /api/comments',
      'POST /api/auth/login',
      'GET /api/users/me'
    ],
    demo: {
      admin: 'admin@example.com / admin123',
      author: 'author@example.com / author123',
      user: 'user@example.com / user123'
    }
  });
});

// News endpoints
app.get('/api/news', (req, res) => {
  res.json(db.news);
});

app.get('/api/news/:id', (req, res) => {
  const id = parseInt(req.params.id);
  const news = db.news.find(n => n.id === id);
  news ? res.json(news) : res.status(404).json({ error: 'Not found' });
});

app.post('/api/news', (req, res) => {
  const newId = db.news.length ? Math.max(...db.news.map(n => n.id)) + 1 : 1;
  const token = req.headers.authorization;
  let user = db.users[0];
  
  if (token && token.includes('mock_token_')) {
    const userId = parseInt(token.split('_')[2]);
    user = db.users.find(u => u.id === userId) || db.users[0];
  }
  
  const newNews = {
    id: newId,
    title: req.body.title || 'Untitled',
    content: req.body.content || '',
    author_id: user.id,
    publication_date: new Date().toISOString(),
    author: user
  };
  
  db.news.push(newNews);
  res.status(201).json(newNews);
});

// Comments endpoints
app.get('/api/comments', (req, res) => {
  const newsId = parseInt(req.query.news_id);
  const comments = newsId 
    ? db.comments.filter(c => c.news_id === newsId)
    : db.comments;
  res.json(comments);
});

app.post('/api/comments', (req, res) => {
  const newId = db.comments.length ? Math.max(...db.comments.map(c => c.id)) + 1 : 1;
  const token = req.headers.authorization;
  let user = db.users[2];
  
  if (token && token.includes('mock_token_')) {
    const userId = parseInt(token.split('_')[2]);
    user = db.users.find(u => u.id === userId) || db.users[2];
  }
  
  const newComment = {
    id: newId,
    text: req.body.text || '',
    news_id: parseInt(req.query.news_id) || 1,
    author_id: user.id,
    created_at: new Date().toISOString(),
    author: user
  };
  
  db.comments.push(newComment);
  res.status(201).json(newComment);
});

// Auth endpoints
app.post('/api/auth/login', (req, res) => {
  const { email, password } = req.body;
  let user = null;
  
  if (email === 'admin@example.com' && password === 'admin123') {
    user = db.users[0];
  } else if (email === 'author@example.com' && password === 'author123') {
    user = db.users[1];
  } else if (email === 'user@example.com' && password === 'user123') {
    user = db.users[2];
  }
  
  if (user) {
    res.json({
      access_token: `mock_token_${user.id}`,
      token_type: 'bearer',
      user: user
    });
  } else {
    res.status(401).json({ error: 'Invalid credentials' });
  }
});

app.get('/api/users/me', (req, res) => {
  const token = req.headers.authorization;
  if (token && token.includes('mock_token_')) {
    const userId = parseInt(token.split('_')[2]);
    const user = db.users.find(u => u.id === userId);
    user ? res.json(user) : res.status(401).json({ error: 'Unauthorized' });
  } else {
    res.status(401).json({ error: 'No token provided' });
  }
});

// Запуск сервера
async function startServer() {
  await loadData();
  enrichData();
  
  app.listen(PORT, () => {
    console.log(`🚀 Server running at http://localhost:${PORT}`);
    console.log(`📰 Frontend: http://localhost:5173`);
    console.log('\n🔗 Endpoints:');
    console.log('  GET  /api/news');
    console.log('  GET  /api/news/:id');
    console.log('  POST /api/news');
    console.log('  POST /api/auth/login');
    console.log('  GET  /api/comments?news_id=:id');
    console.log('  POST /api/comments');
    console.log('\n🔐 Demo accounts:');
    console.log('  👑 Admin: admin@example.com / admin123');
    console.log('  ✍️  Author: author@example.com / author123');
    console.log('  👤 User: user@example.com / user123');
  });
}

startServer();
