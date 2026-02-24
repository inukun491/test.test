class CacheKeys:
    @staticmethod
    def news_list(skip: int, limit: int) -> str:
        return f"news:list:{skip}:{limit}"

    @staticmethod
    def news_item(news_id: int) -> str:
        return f"news:item:{news_id}"

    @staticmethod
    def user_profile(user_id: int) -> str:
        return f"user:profile:{user_id}"

    @staticmethod
    def user_by_email(email: str) -> str:
        return f"user:email:{email}"

    @staticmethod
    def session(refresh_token: str) -> str:
        return f"session:{refresh_token}"

    @staticmethod
    def user_sessions(user_id: int) -> str:
        return f"user_sessions:{user_id}"