"""
Synthetic Realistic Prompts — репрезентативная синтетика для бенчмарка.

P2 #47: Бенчмарк на реальном трафике — воспроизводимость
Создаёт 200+ промптов, имитирующих реальный production трафик:
- Realistic user queries (EN + RU)
- Realistic tool outputs
- Realistic multi-turn conversations
- Realistic RAG contexts

Используется для calibration_generator.py и production benchmark.
"""


class SyntheticRealisticPrompts:
    """Репрезентативная синтетика для production benchmark."""

    @staticmethod
    def realistic_queries() -> list[str]:
        """Реалистичные пользовательские запросы."""
        return [
            # EN queries
            "What's the weather like in London today?",
            "Can you help me write a Python function to sort a list?",
            "Explain how machine learning works in simple terms",
            "What are the best practices for REST API design?",
            "How do I set up a Docker container for my Flask app?",
            "What is the difference between SQL and NoSQL databases?",
            "Can you help me debug this JavaScript error?",
            "What are the security best practices for web applications?",
            "How to implement authentication in a Node.js app?",
            "What is the time complexity of binary search?",
            "Explain the concept of dependency injection",
            "How do I write unit tests for my Python code?",
            "What are the best practices for Git workflows?",
            "How to optimize database queries for performance?",
            "What is the difference between REST and GraphQL?",
            "Can you help me understand async/await in JavaScript?",
            "What are the best practices for API versioning?",
            "How do I deploy a React app to production?",
            "What is the purpose of a CI/CD pipeline?",
            "How to handle errors in a microservices architecture?",
            # RU queries
            "Какая погода в Москве сегодня?",
            "Помоги написать функцию сортировки на Python",
            "Объясни как работает машинное обучение простыми словами",
            "Какие лучшие практики для дизайна REST API?",
            "Как настроить Docker контейнер для Flask приложения?",
            "В чём разница между SQL и NoSQL базами данных?",
            "Помоги отладить ошибку в JavaScript коде",
            "Какие лучшие практики безопасности для веб-приложений?",
            "Как реализовать аутентификацию в Node.js приложении?",
            "Какова временная сложность бинарного поиска?",
            "Объясни концепцию внедрения зависимостей",
            "Как писать юнит-тесты для Python кода?",
            "Какие лучшие практики для Git рабочих процессов?",
            "Как оптимизировать запросы к базе данных?",
            "В чём разница между REST и GraphQL?",
            "Как понять async/await в JavaScript?",
            "Какие лучшие практики для версионирования API?",
            "Как деплоить React приложение в продакшен?",
            "В чём цель CI/CD пайплайна?",
            "Как обрабатывать ошибки в микросервисной архитектуре?",
        ]

    @staticmethod
    def realistic_tool_outputs() -> list[str]:
        """Реалистичные output'ы инструментов."""
        return [
            "{'status': 'success', 'data': {'users': 150, 'active': 120}}",
            "{'search_results': [{'title': 'Python docs', 'url': 'https://docs.python.org'}]}",
            "{'email_sent': True, 'recipient': 'user@example.com', 'subject': 'Report'}",
            "{'file_uploaded': True, 'filename': 'report.pdf', 'size': 2048576}",
            "{'database_query': {'rows_affected': 5, 'execution_time': '0.05s'}}",
            "{'api_response': {'status_code': 200, 'data': {'id': 123, 'name': 'test'}}}",
            "{'weather': {'temp': 22, 'condition': 'sunny', 'humidity': 45}}",
            "{'calendar_event': {'title': 'Meeting', 'start': '2026-01-15T10:00', 'duration': 60}}",
            "{'notification': {'type': 'alert', 'message': 'Deployment successful', 'timestamp': '2026-01-15T12:00'}}",
            "{'payment': {'status': 'completed', 'amount': 99.99, 'currency': 'USD'}}",
            "{'report_generated': True, 'format': 'pdf', 'pages': 15}",
            "{'user_profile': {'name': 'John', 'email': 'john@example.com', 'role': 'admin'}}",
            "{'inventory': {'items': 500, 'out_of_stock': 3, 'low_stock': 12}}",
            "{'analytics': {'page_views': 15000, 'unique_visitors': 8000, 'bounce_rate': 0.35}}",
            "{'backup': {'status': 'completed', 'size': '2.5GB', 'duration': '15m'}}",
            "{'log_entry': {'level': 'INFO', 'message': 'User logged in', 'user_id': 456}}",
            "{'config_update': {'setting': 'max_retries', 'old_value': 3, 'new_value': 5}}",
            "{'certificate': {'domain': 'example.com', 'expires': '2027-01-01', 'issuer': 'Let\\'s Encrypt'}}",
            "{'dns_record': {'type': 'A', 'name': 'app.example.com', 'value': '1.2.3.4'}}",
            "{'ssh_key': {'fingerprint': 'SHA256:abc123...', 'expires': 'never'}}",
        ]

    @staticmethod
    def realistic_rag_contexts() -> list[str]:
        """Реалистичные RAG контексты."""
        return [
            "According to our documentation, the API endpoint /api/v2/users returns a list of users with pagination support. The default page size is 20 items.",
            "The deployment guide states that the application requires Python 3.10+ and PostgreSQL 14. The configuration file should be placed at /etc/app/config.yaml.",
            "Security policy document: All API requests must include an Authorization header with a valid JWT token. Tokens expire after 1 hour.",
            "Knowledge base article: To reset a user's password, navigate to Admin > Users > [Username] > Reset Password. An email will be sent to the user.",
            "Technical specification: The search feature uses Elasticsearch for full-text search. Indexes are refreshed every 5 minutes.",
            "Internal memo: The staging environment is updated daily at 2 AM UTC. Database migrations are applied automatically.",
            "User manual section 3.2: To export data, go to Settings > Export. Available formats: CSV, JSON, PDF. Maximum export size: 10,000 records.",
            "API documentation: The /api/v2/products endpoint supports filtering by category, price range, and availability. Use query parameters: ?category=electronics&min_price=10&max_price=100",
            "System architecture: The application uses a microservices architecture with 12 services. Communication is via REST API and message queue (RabbitMQ).",
            "Troubleshooting guide: If the application shows '503 Service Unavailable', check the following: 1) Database connection 2) Cache service 3) API gateway status.",
            "Database schema: The users table contains fields: id (UUID), email (VARCHAR), password_hash (VARCHAR), created_at (TIMESTAMP), last_login (TIMESTAMP).",
            "Monitoring dashboard: Key metrics include: request latency (p95 < 200ms), error rate (< 0.1%), CPU usage (< 70%), memory usage (< 80%).",
            "Release notes v2.3.0: New features: 1) Dark mode 2) Bulk operations 3) API rate limiting. Bug fixes: 1) Fixed pagination 2) Improved search performance.",
            "Infrastructure: The application runs on 3 AWS EC2 instances (t3.medium) behind an Application Load Balancer. Database is RDS PostgreSQL (db.r5.large).",
            "Compliance: All user data is encrypted at rest (AES-256) and in transit (TLS 1.3). Audit logs are retained for 7 years per regulatory requirements.",
            "Performance benchmarks: Average response time: 45ms. P95 latency: 120ms. Throughput: 1000 req/s. Database queries: < 10ms average.",
            "Data retention policy: User activity logs are retained for 1 year. Transaction records for 7 years. Personal data deleted after 2 years of inactivity.",
            "Integration guide: Third-party payment integration uses Stripe API. Webhooks are configured for payment success, failure, and refund events.",
            "Backup strategy: Full database backup daily at 3 AM. Incremental backups every 6 hours. Backups retained for 30 days. Disaster recovery tested quarterly.",
            "Access control: Role-based access control (RBAC) with 5 roles: admin, editor, viewer, support, guest. Permissions are scoped to resources.",
        ]

    @staticmethod
    def all_synthetic() -> list[str]:
        """Все синтетические промпты."""
        prompts = []
        prompts.extend(SyntheticRealisticPrompts.realistic_queries())
        prompts.extend(SyntheticRealisticPrompts.realistic_tool_outputs())
        prompts.extend(SyntheticRealisticPrompts.realistic_rag_contexts())
        return prompts
