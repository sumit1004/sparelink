"""Local SMTP edge cases. Does not send messages or open a DB connection."""
import smtplib
import unittest
from unittest.mock import Mock, patch
from app.delivery import email, DeliveryUncertain, failure_label

class DeliveryTests(unittest.TestCase):
    def send(self,client):
        with patch('app.delivery.connect',return_value=client), patch('app.delivery.env',return_value='sender@example.invalid'):
            email('recipient@example.invalid','Test','Test','unique-key')
    def test_accepted_message_is_not_replayed_on_close_error(self):
        client=Mock()
        client.send_message.return_value={}
        client.close.side_effect=OSError()
        self.send(client)
        client.send_message.assert_called_once()
    def test_unknown_delivery_is_held(self):
        client=Mock()
        client.send_message.side_effect=smtplib.SMTPServerDisconnected('no reply')
        with self.assertRaises(DeliveryUncertain): self.send(client)
    def test_explicit_provider_rejection(self):
        client=Mock()
        client.send_message.side_effect=smtplib.SMTPDataError(451,b'Temporary failure')
        with self.assertRaises(smtplib.SMTPDataError): self.send(client)
    def test_provider_text_redacted(self):
        self.assertEqual(failure_label(smtplib.SMTPAuthenticationError(535,b'sensitive error')),'SMTPAuthenticationError (535)')
    def test_s3_missing_object_maps_to_file_not_found(self):
        from botocore.exceptions import ClientError
        from app.assets import storage
        fake_s3=Mock()
        fake_s3.get_object.side_effect=ClientError({'Error':{'Code':'NoSuchKey','Message':'Missing'}},'GetObject')
        with patch('app.assets.env',side_effect=lambda k,d='':'test-bucket' if k=='S3_BUCKET' else d), patch('app.assets._s3',return_value=fake_s3):
            with self.assertRaises(FileNotFoundError):
                storage('missing-key','get')

if __name__=='__main__': unittest.main()
