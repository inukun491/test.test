"""Add mock data

Revision ID: 002
Revises: 001
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import table, column, String, Integer, Boolean, Text
from datetime import datetime
import json

# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade():
    # Define tables for data insertion
    users_table = table('users',
                        column('id', Integer),
                        column('name', String),
                        column('email', String),
                        column('is_verified', Boolean),
                        column('avatar_url', String)
                        )

    news_table = table('news',
                       column('id', Integer),
                       column('title', String),
                       column('content', sa.JSON),
                       column('author_id', Integer),
                       column('cover_url', String)
                       )

    comments_table = table('comments',
                           column('id', Integer),
                           column('text', Text),
                           column('news_id', Integer),
                           column('author_id', Integer)
                           )

    # Insert mock users
    op.bulk_insert(users_table,
                   [
                       {
                           'id': 1,
                           'name': 'Иван Петров',
                           'email': 'ivan@example.com',
                           'is_verified': True,
                           'avatar_url': 'https://example.com/avatars/ivan.jpg'
                       },
                       {
                           'id': 2,
                           'name': 'Мария Сидорова',
                           'email': 'maria@example.com',
                           'is_verified': True,
                           'avatar_url': 'https://example.com/avatars/maria.jpg'
                       },
                       {
                           'id': 3,
                           'name': 'Алексей Козлов',
                           'email': 'alex@example.com',
                           'is_verified': False,
                           'avatar_url': 'https://example.com/avatars/alex.jpg'
                       }
                   ]
                   )

    # Insert mock news
    op.bulk_insert(news_table,
                   [
                       {
                           'id': 1,
                           'title': 'Новость о технологиях',
                           'content': json.dumps({
                               'blocks': [
                                   {'type': 'paragraph', 'text': 'Это первая новость о современных технологиях.'},
                                   {'type': 'paragraph', 'text': 'Здесь может быть много интересного контента.'}
                               ]
                           }),
                           'author_id': 1,
                           'cover_url': 'https://example.com/covers/tech.jpg'
                       },
                       {
                           'id': 2,
                           'title': 'Спортивные события',
                           'content': json.dumps({
                               'blocks': [
                                   {'type': 'header', 'text': 'Важное спортивное событие'},
                                   {'type': 'paragraph', 'text': 'Описание спортивных достижений.'}
                               ]
                           }),
                           'author_id': 2,
                           'cover_url': 'https://example.com/covers/sports.jpg'
                       }
                   ]
                   )

    # Insert mock comments
    op.bulk_insert(comments_table,
                   [
                       {
                           'id': 1,
                           'text': 'Отличная новость! Спасибо за информацию.',
                           'news_id': 1,
                           'author_id': 2
                       },
                       {
                           'id': 2,
                           'text': 'Интересный материал, жду продолжения.',
                           'news_id': 1,
                           'author_id': 3
                       },
                       {
                           'id': 3,
                           'text': 'Поздравляю с победой!',
                           'news_id': 2,
                           'author_id': 1
                       }
                   ]
                   )


def downgrade():
    # Delete mock data
    op.execute("DELETE FROM comments")
    op.execute("DELETE FROM news")
    op.execute("DELETE FROM users")