from abc import ABC, abstractmethod
from datetime import datetime, timezone
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
import smtplib
import socket
from typing import Dict, Any

from config import settings


class BaseMailProvider(ABC):
    """Dış e-posta sağlayıcıları (Out Services -> Mailing) için soyut Provider arayüzü."""

    @abstractmethod
    def send_email(self, to_email: str, subject: str, html_body: str, text_body: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_status(self) -> Dict[str, Any]:
        pass


class MailtrapSMTPProvider(BaseMailProvider):
    """Mailtrap Sandbox SMTP (sandbox.smtp.mailtrap.io:2525) somut Provider implementasyonu."""

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        from_email: str,
        from_name: str,
    ):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.from_email = from_email
        self.from_name = from_name

    def send_email(self, to_email: str, subject: str, html_body: str, text_body: str) -> Dict[str, Any]:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = str(Header(subject, "utf-8"))
        msg["From"] = formataddr((str(Header(self.from_name, "utf-8")), self.from_email))
        msg["To"] = to_email

        part_text = MIMEText(text_body, "plain", "utf-8")
        part_html = MIMEText(html_body, "html", "utf-8")
        msg.attach(part_text)
        msg.attach(part_html)

        candidate_ports = [self.port]
        if self.port == 2525:
            candidate_ports.append(587)

        used_port = self.port
        last_error: Exception | None = None

        for port in candidate_ports:
            # Birden fazla DNS IP'sinde port engelliyse 60s beklememek için hızlı ön kontrol
            if len(candidate_ports) > 1 and port == 2525:
                try:
                    first_ip = socket.gethostbyname(self.host)
                    with socket.create_connection((first_ip, port), timeout=3):
                        pass
                except OSError as exc:
                    last_error = exc
                    continue

            try:
                if port == 465:
                    with smtplib.SMTP_SSL(self.host, port, timeout=10) as server:
                        server.ehlo()
                        server.login(self.username, self.password)
                        server.sendmail(self.from_email, [to_email], msg.as_string())
                else:
                    with smtplib.SMTP(self.host, port, timeout=10) as server:
                        server.ehlo()
                        try:
                            server.starttls()
                            server.ehlo()
                        except smtplib.SMTPException:
                            pass
                        server.login(self.username, self.password)
                        server.sendmail(self.from_email, [to_email], msg.as_string())
                used_port = port
                last_error = None
                break
            except (TimeoutError, OSError, smtplib.SMTPConnectError) as exc:
                last_error = exc
                continue

        if last_error is not None:
            raise last_error

        return {
            "delivered": True,
            "provider": "mailtrap_smtp",
            "host": self.host,
            "port": used_port,
            "to": to_email,
            "subject": subject,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "detail": f"E-posta Mailtrap Sandbox SMTP ({self.host}:{used_port}) üzerinden başarıyla iletildi.",
        }

    def get_status(self) -> Dict[str, Any]:
        return {
            "provider": "mailtrap_smtp",
            "configured": True,
            "mode": "live_sandbox",
            "host": self.host,
            "port": self.port,
            "from_email": self.from_email,
            "from_name": self.from_name,
            "message": "Mailtrap Sandbox SMTP kimlik bilgileri aktif ve gönderime hazır.",
        }


class MockMailProvider(BaseMailProvider):
    """
    Mailtrap kimlik bilgileri (.env) henüz tanımlanmadığında geliştirme ortamında
    uygulamanın kesintisiz çalışması için devreye giren güvenli yedek Provider.
    """

    def __init__(self, from_email: str, from_name: str):
        self.from_email = from_email
        self.from_name = from_name

    def send_email(self, to_email: str, subject: str, html_body: str, text_body: str) -> Dict[str, Any]:
        timestamp = datetime.now(timezone.utc).isoformat()
        print("=" * 64)
        print(f"[MOCK MAIL PROVIDER] {timestamp}")
        print(f"From   : {self.from_name} <{self.from_email}>")
        print(f"To     : {to_email}")
        print(f"Subject: {subject}")
        print("-" * 64)
        print(text_body.strip())
        print("=" * 64)

        return {
            "delivered": True,
            "provider": "mock_console",
            "host": "local-console",
            "port": 0,
            "to": to_email,
            "subject": subject,
            "timestamp": timestamp,
            "detail": (
                "Mailtrap kimlik bilgileri backend/.env dosyasında henüz tanımlı değil. "
                "E-posta simüle edilerek sunucu konsoluna yazdırıldı."
            ),
        }

    def get_status(self) -> Dict[str, Any]:
        return {
            "provider": "mock_console",
            "configured": False,
            "mode": "mock_fallback",
            "host": settings.mailtrap_host,
            "port": settings.mailtrap_port,
            "from_email": self.from_email,
            "from_name": self.from_name,
            "message": (
                "Mailtrap SMTP yapılandırılmamış. Canlı sandbox gönderimi için "
                "backend/.env dosyasına MAILTRAP_USERNAME ve MAILTRAP_PASSWORD ekleyin."
            ),
        }


def get_mail_provider() -> BaseMailProvider:
    """Yapılandırmaya göre aktif Mail Provider örneğini döndürür."""
    if settings.mail_provider == "mailtrap" and settings.is_mailtrap_configured:
        return MailtrapSMTPProvider(
            host=settings.mailtrap_host,
            port=settings.mailtrap_port,
            username=settings.mailtrap_username,
            password=settings.mailtrap_password,
            from_email=settings.mail_from_email,
            from_name=settings.mail_from_name,
        )
    return MockMailProvider(
        from_email=settings.mail_from_email,
        from_name=settings.mail_from_name,
    )
