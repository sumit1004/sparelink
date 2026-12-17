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
        try: from botocore.exceptions import ClientError
        except ImportError: self.skipTest('Legacy S3 SDK is an optional dependency')
        from app.assets import storage
        fake_s3=Mock()
        fake_s3.get_object.side_effect=ClientError({'Error':{'Code':'NoSuchKey','Message':'Missing'}},'GetObject')
        with patch('app.assets.env',side_effect=lambda k,d='':'test-bucket' if k=='S3_BUCKET' else d), patch('app.assets._s3',return_value=fake_s3):
            with self.assertRaises(FileNotFoundError):
                storage('missing-key','get',provider='s3')

    def test_cloudinary_private_upload_records_metadata(self):
        from app.assets import storage
        result={'asset_id':'asset-1','public_id':'sparelink/opaque','resource_type':'raw','type':'authenticated'}
        with patch('app.assets.env',side_effect=lambda k,d='': {'CLOUDINARY_CLOUD_NAME':'test','CLOUDINARY_API_KEY':'key','CLOUDINARY_API_SECRET':'secret','CLOUDINARY_FOLDER':'sparelink'}.get(k,d)), patch('app.assets.cloudinary.uploader.upload',return_value=result) as upload:
            self.assertEqual(storage('opaque','put',b'%PDF-test',provider='cloudinary'),result)
        self.assertEqual(upload.call_args.kwargs['type'],'authenticated')
        self.assertEqual(upload.call_args.kwargs['resource_type'],'raw')
        self.assertFalse(upload.call_args.kwargs['overwrite'])

    def test_cloudinary_download_streams_signed_private_content(self):
        from app.assets import storage
        response=Mock(status_code=200,content=b'%PDF-original')
        response.raise_for_status.return_value=None
        with patch('app.assets.env',side_effect=lambda k,d='': {'CLOUDINARY_CLOUD_NAME':'test','CLOUDINARY_API_KEY':'key','CLOUDINARY_API_SECRET':'secret','CLOUDINARY_FOLDER':'sparelink','SIGNED_DOWNLOAD_SECONDS':'120'}.get(k,d)), patch('app.assets.cloudinary.utils.private_download_url',return_value='https://signed.invalid/file') as signed, patch('app.assets.httpx.get',return_value=response) as get:
            self.assertEqual(storage('opaque','get',provider='cloudinary').read(),b'%PDF-original')
        self.assertEqual(signed.call_args.kwargs['type'],'authenticated')
        self.assertEqual(get.call_args.kwargs['follow_redirects'],False)

    def test_cloudinary_rejects_missing_credentials(self):
        from app.assets import storage
        with patch('app.assets.env',return_value=''):
            with self.assertRaisesRegex(RuntimeError,'Cloudinary credentials'):
                storage('opaque','put',b'%PDF-test',provider='cloudinary')

    def test_cloudinary_delete_targets_authenticated_raw_asset(self):
        from app.assets import storage
        with patch('app.assets.env',side_effect=lambda k,d='': {'CLOUDINARY_CLOUD_NAME':'test','CLOUDINARY_API_KEY':'key','CLOUDINARY_API_SECRET':'secret','CLOUDINARY_FOLDER':'sparelink'}.get(k,d)), patch('app.assets.cloudinary.uploader.destroy',return_value={'result':'ok'}) as destroy:
            storage('opaque','delete',provider='cloudinary')
        self.assertEqual(destroy.call_args.args[0],'sparelink/opaque')
        self.assertEqual(destroy.call_args.kwargs['type'],'authenticated')

    def test_cloudinary_download_timeout_is_not_silently_fallbacked(self):
        import httpx
        from app.assets import storage
        with patch('app.assets.env',side_effect=lambda k,d='': {'CLOUDINARY_CLOUD_NAME':'test','CLOUDINARY_API_KEY':'key','CLOUDINARY_API_SECRET':'secret','CLOUDINARY_FOLDER':'sparelink'}.get(k,d)), patch('app.assets.cloudinary.utils.private_download_url',return_value='https://signed.invalid/file'), patch('app.assets.httpx.get',side_effect=httpx.TimeoutException('timeout')):
            with self.assertRaises(httpx.TimeoutException):
                storage('opaque','get',provider='cloudinary')

if __name__=='__main__': unittest.main()
