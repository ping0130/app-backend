from flask_mail import Message
from flask import current_app

class EmailService:
    """针对 126 邮箱的邮件发送公共类"""

    @staticmethod
    def send_email(to_email: str, subject: str, body: str):
        """
        发送邮件
        :param to_email: 收件人邮箱
        :param subject: 邮件主题
        :param body: 邮件正文
        :return: (success: bool, message: str)
        """
        try:
            mail = current_app.extensions['mail']
            
            # 发件人必须等于 MAIL_USERNAME
            sender = current_app.config.get("MAIL_USERNAME")
            
            msg = Message(
                subject=subject,
                recipients=[to_email],
                body=body,
                sender=sender
            )
            mail.send(msg)
            return True, "邮件发送成功"
        except Exception as e:
            return False, str(e)
