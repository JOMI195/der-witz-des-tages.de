from appEmail.tasks import send_django_mail_with_logo


def test_html_mail_carries_the_logo_inline(mailoutbox, settings):
    send_django_mail_with_logo(
        template_name="joke_newsletter/newsletter_confirmation.html",
        context={"subject": "Hallo", "reciever": None, "home_link": "https://x.test"},
        from_email=settings.DEFAULT_FROM_EMAIL,
        to_emails=["fan@der-witz-des-tages.local"],
    )

    mail = mailoutbox[0]
    assert mail.subject == "Hallo"
    assert mail.content_subtype == "html"
    assert 'cid:logo_image' in mail.body
    logo = mail.attachments[0]
    assert logo["Content-ID"] == "<logo_image>"
    assert logo.get_filename() == "witz-des-tages-logo.png"
