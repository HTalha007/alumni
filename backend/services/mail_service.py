from html import escape
from typing import Dict, Any, Optional

from providers.mail_provider import BaseMailProvider, get_mail_provider


class MailService:
    """
    [Controller] -> Service -> Provider akışında e-posta iş mantığını ve
    İstanbul Üniversitesi kurumsal e-posta şablonlarını yöneten Service katmanı.
    """

    def __init__(self, provider: Optional[BaseMailProvider] = None):
        self._explicit_provider = provider

    @property
    def provider(self) -> BaseMailProvider:
        if self._explicit_provider is not None:
            return self._explicit_provider
        return get_mail_provider()

    def get_provider_status(self) -> Dict[str, Any]:
        return self.provider.get_status()

    def _wrap_editorial_html(self, kicker: str, heading: str, body_html: str) -> str:
        return f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <title>{escape(heading)}</title>
</head>
<body style="margin:0;padding:24px;background-color:#FAF9F6;color:#161616;font-family:Arial,Helvetica,sans-serif;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:600px;margin:0 auto;background-color:#FFFFFF;border:1px solid #E2DFD7;">
    <tr>
      <td style="padding:24px 28px;border-bottom:3px solid #0F2942;background-color:#FAF9F6;">
        <div style="font-size:11px;letter-spacing:1.2px;text-transform:uppercase;color:#7C1D26;font-weight:bold;margin-bottom:6px;">
          {escape(kicker)}
        </div>
        <div style="font-family:Georgia,serif;font-size:22px;font-weight:bold;color:#161616;">
          {escape(heading)}
        </div>
      </td>
    </tr>
    <tr>
      <td style="padding:28px;font-size:14px;line-height:1.65;color:#161616;">
        {body_html}
      </td>
    </tr>
    <tr>
      <td style="padding:18px 28px;background-color:#F2F0EA;border-top:1px solid #E2DFD7;font-size:12px;color:#5A5854;">
        İstanbul Üniversitesi Mezun Platformu &bull; Kuruluş 1453<br />
        Bu ileti sistem tarafından otomatik olarak gönderilmiştir.
      </td>
    </tr>
  </table>
</body>
</html>"""

    def send_test_email(
        self,
        to_email: str,
        subject: str = "İstanbul Üniversitesi Mezun Platformu — Mailtrap Test İletisi",
        message: str = "Yönetici paneli üzerinden gönderilen SMTP bağlantı doğrulama e-postasıdır.",
    ) -> Dict[str, Any]:
        body_html = f"""
        <p style="margin:0 0 14px 0;">Sayın Yönetici,</p>
        <p style="margin:0 0 14px 0;">{escape(message)}</p>
        <div style="padding:14px 16px;background-color:#F2F0EA;border-left:3px solid #0F2942;font-family:monospace;font-size:12px;color:#161616;">
          Mimari Akış: Controller -&gt; MailService -&gt; MailtrapSMTPProvider
        </div>
        """
        html_body = self._wrap_editorial_html(
            kicker="Rektörlük Koordinatörlüğü • Sistem Bildirimi",
            heading=subject,
            body_html=body_html,
        )
        text_body = (
            f"İstanbul Üniversitesi Mezun Platformu\n\n"
            f"{subject}\n\n"
            f"{message}\n\n"
            f"Mimari Akış: Controller -> MailService -> MailtrapSMTPProvider\n"
        )
        return self.provider.send_email(
            to_email=to_email,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )

    def send_welcome_email(
        self,
        user_name: str,
        user_email: str,
        role: str,
        department: str,
        login_url: str,
    ) -> Dict[str, Any]:
        role_label = "Aktif Öğrenci" if role == "student" else "Mezun Mensup"
        subject = "İstanbul Üniversitesi Mezun Platformuna Hoş Geldiniz"
        body_html = f"""
        <p style="margin:0 0 14px 0;">Sayın <strong>{escape(user_name)}</strong>,</p>
        <p style="margin:0 0 14px 0;">
          İstanbul Üniversitesi Mezun Platformu kaydınız başarıyla oluşturuldu.
          Akademik ağımıza katıldığınız için memnuniyet duyuyoruz.
        </p>
        <table role="presentation" width="100%" cellspacing="0" cellpadding="8" style="margin:16px 0;background-color:#FAF9F6;border:1px solid #E2DFD7;font-size:13px;">
          <tr>
            <td style="color:#5A5854;width:40%;">Üyelik Statüsü</td>
            <td style="font-weight:bold;color:#0F2942;">{escape(role_label)}</td>
          </tr>
          <tr>
            <td style="color:#5A5854;">Fakülte / Bölüm</td>
            <td style="font-weight:bold;color:#161616;">{escape(department)}</td>
          </tr>
          <tr>
            <td style="color:#5A5854;">Kayıtlı E-posta</td>
            <td style="font-family:monospace;color:#161616;">{escape(user_email)}</td>
          </tr>
        </table>
        <p style="margin:20px 0 0 0;">
          <a href="{escape(login_url)}" style="display:inline-block;padding:10px 18px;background-color:#0F2942;color:#FFFFFF;text-decoration:none;font-size:13px;font-weight:bold;">
            Platforma Giriş Yap
          </a>
        </p>
        """
        html_body = self._wrap_editorial_html(
            kicker="Yeni Mensup Kaydı • 1453 Mezun Ağı",
            heading="Aramıza Hoş Geldiniz",
            body_html=body_html,
        )
        text_body = (
            f"Sayın {user_name},\n\n"
            f"İstanbul Üniversitesi Mezun Platformu kaydınız başarıyla oluşturuldu.\n"
            f"Statü: {role_label}\n"
            f"Fakülte / Bölüm: {department}\n"
            f"Giriş adresi: {login_url}\n"
        )
        return self.provider.send_email(
            to_email=user_email,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )

    def send_password_reset_email(
        self,
        user_name: str,
        user_email: str,
        reset_token: str,
        reset_url: str,
        expires_minutes: int = 30,
    ) -> Dict[str, Any]:
        subject = "Parola Sıfırlama Talebi — İstanbul Üniversitesi Mezun Platformu"
        body_html = f"""
        <p style="margin:0 0 14px 0;">Sayın <strong>{escape(user_name)}</strong>,</p>
        <p style="margin:0 0 14px 0;">
          Hesabınız için bir parola sıfırlama talebi alınmıştır. Aşağıdaki bağlantıyı kullanarak veya
          doğrulama kodunu parola sıfırlama ekranına girerek yeni parolanızı belirleyebilirsiniz.
        </p>
        <div style="margin:18px 0;padding:14px 16px;background-color:#F2F0EA;border:1px solid #E2DFD7;">
          <div style="font-size:11px;text-transform:uppercase;color:#5A5854;margin-bottom:6px;">
            Tek Kullanımlık Sıfırlama Kodu ({expires_minutes} dakika geçerlidir)
          </div>
          <div style="font-family:monospace;font-size:15px;font-weight:bold;color:#7C1D26;word-break:break-all;">
            {escape(reset_token)}
          </div>
        </div>
        <p style="margin:18px 0;">
          <a href="{escape(reset_url)}" style="display:inline-block;padding:10px 18px;background-color:#0F2942;color:#FFFFFF;text-decoration:none;font-size:13px;font-weight:bold;">
            Parolamı Sıfırla
          </a>
        </p>
        <p style="margin:14px 0 0 0;font-size:12px;color:#5A5854;">
          Bu talebi siz oluşturmadıysanız bu e-postayı dikkate almayabilirsiniz; mevcut parolanız değişmeyecektir.
        </p>
        """
        html_body = self._wrap_editorial_html(
            kicker="Hesap Güvenliği • Parola Sıfırlama",
            heading="Parola Sıfırlama İsteği",
            body_html=body_html,
        )
        text_body = (
            f"Sayın {user_name},\n\n"
            f"Hesabınız için parola sıfırlama talebi alınmıştır.\n"
            f"Sıfırlama Kodu ({expires_minutes} dakika geçerlidir): {reset_token}\n"
            f"Sıfırlama Bağlantısı: {reset_url}\n\n"
            f"Bu talebi siz oluşturmadıysanız bu e-postayı yok sayabilirsiniz.\n"
        )
        return self.provider.send_email(
            to_email=user_email,
            subject=subject,
            html_body=html_body,
            text_body=text_body,
        )


mail_service = MailService()
