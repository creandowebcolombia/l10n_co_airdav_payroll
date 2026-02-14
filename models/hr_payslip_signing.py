# -*- coding: utf-8 -*-
import base64
import hashlib
import io
import logging
import os
import zipfile
from datetime import datetime, timedelta
from lxml import etree
import pytz

from odoo import _, fields, models, tools
from odoo.exceptions import UserError, ValidationError

try:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.serialization import load_pem_private_key, pkcs12
    from cryptography.hazmat.backends import default_backend
    from OpenSSL import crypto
except ImportError:
    pass

_logger = logging.getLogger(__name__)

class HrPayslipEdis(models.AbstractModel):
    _name = "hr.payslip.edis"
    _description = "Electronic Payroll XML Signing and Sending"

    def _generate_signature(
        self,
        data_xml_document,
        template_signature_data_xml,
        dian_constants,
        data_constants_document,
    ):
        data_xml_keyinfo_base = ""
        data_xml_politics = ""
        data_xml_SignedProperties_base = ""
        data_xml_SigningTime = ""
        data_xml_SignatureValue = ""
        
        # Public Certificate
        data_public_certificate_base = dian_constants["Certificate"]
        
        # Signature Politics
        data_xml_politics = self._generate_signature_politics(
            dian_constants["document_repository"]
        )
        
        # Signing Time
        data_xml_SigningTime = self._generate_signature_signingtime()
        
        # Reference 0 (Entire Document)
        data_xml_signature_ref_zero = self._generate_signature_ref0(
            data_xml_document,
            dian_constants["document_repository"],
            dian_constants["CertificateKey"],
        )
        
        data_xml_signature = self._update_signature(
            template_signature_data_xml,
            data_xml_signature_ref_zero,
            data_public_certificate_base,
            data_xml_keyinfo_base,
            data_xml_politics,
            data_xml_SignedProperties_base,
            data_xml_SigningTime,
            dian_constants,
            data_xml_SignatureValue,
            data_constants_document,
        )
        
        parser = etree.XMLParser(remove_blank_text=True)
        data_xml_signature = etree.tostring(
            etree.XML(data_xml_signature, parser=parser)
        ).decode()
        
        # KeyInfo processing
        KeyInfo = etree.fromstring(data_xml_signature.encode())
        KeyInfo = etree.tostring(KeyInfo[2]).decode()
        
        # Namespace adjustment for KeyInfo
        xmlns = self._get_signature_namespaces(data_constants_document.get("InvoiceTypeCode"))
        KeyInfo = KeyInfo.replace(
            'xmlns:ds="http://www.w3.org/2000/09/xmldsig#"', "%s" % xmlns
        )

        data_xml_keyinfo_base = self._generate_signature_ref1(
            KeyInfo,
            dian_constants["document_repository"],
            dian_constants["CertificateKey"],
        )
        data_xml_signature = data_xml_signature.replace(
            "<ds:DigestValue/>",
            "<ds:DigestValue>%s</ds:DigestValue>" % data_xml_keyinfo_base,
            1,
        )
        
        # SignedProperties processing
        SignedProperties = etree.fromstring(data_xml_signature.encode())
        SignedProperties = etree.tostring(SignedProperties[3]) # Object
        SignedProperties = etree.fromstring(SignedProperties)
        SignedProperties = etree.tostring(SignedProperties[0]) # QualifyingProperties
        SignedProperties = etree.fromstring(SignedProperties)
        SignedProperties = etree.tostring(SignedProperties[0]).decode() # SignedProperties

        SignedProperties = SignedProperties.replace(
            'xmlns:xades="http://uri.etsi.org/01903/v1.3.2#" '
            'xmlns:xades141="http://uri.etsi.org/01903/v1.4.1#" '
            'xmlns:ds="http://www.w3.org/2000/09/xmldsig#"',
            "%s" % xmlns,
        )

        data_xml_SignedProperties_base = self._generate_signature_ref2(SignedProperties)
        data_xml_signature = data_xml_signature.replace(
            "<ds:DigestValue/>",
            "<ds:DigestValue>%s</ds:DigestValue>" % data_xml_SignedProperties_base,
            1,
        )
        
        # SignedInfo processing
        Signedinfo = etree.fromstring(data_xml_signature.encode())
        Signedinfo = etree.tostring(Signedinfo[0]).decode()
        
        Signedinfo = Signedinfo.replace(
            'xmlns:ds="http://www.w3.org/2000/09/xmldsig#"', "%s" % xmlns
        )

        data_xml_SignatureValue = self._generate_SignatureValue(Signedinfo)
        
        data_xml_signature = data_xml_signature.replace(
            '-sigvalue"/>',
            '-sigvalue">%s</ds:SignatureValue>' % data_xml_SignatureValue,
            1,
        )
        return data_xml_signature

    def _get_signature_namespaces(self, invoice_type_code):
        if invoice_type_code == "102": # Nomina Individual
             return (
                'xmlns="dian:gov:co:facturaelectronica:NominaIndividual" '
                'xmlns:xs="http://www.w3.org/2001/XMLSchema-instance" '
                'xmlns:ds="http://www.w3.org/2000/09/xmldsig#" '
                'xmlns:ext="urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2" '
                'xmlns:xades="http://uri.etsi.org/01903/v1.3.2#" '
                'xmlns:xades141="http://uri.etsi.org/01903/v1.4.1#" '
                'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
            )
        elif invoice_type_code == "103": # Nomina Ajuste
            return (
                'xmlns="dian:gov:co:facturaelectronica:NominaIndividualDeAjuste" '
                'xmlns:xs="http://www.w3.org/2001/XMLSchema-instance" '
                'xmlns:ds="http://www.w3.org/2000/09/xmldsig#" '
                'xmlns:ext="urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2" '
                'xmlns:xades="http://uri.etsi.org/01903/v1.3.2#" '
                'xmlns:xades141="http://uri.etsi.org/01903/v1.4.1#" '
                'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
            )
        return ""

    def _generate_signature_politics(self, document_repository):
        return "dMoMvtcG5aIzgYo0tIsSQeVJBDnUnfSOfBpxXrmor0Y="

    def _generate_signature_signingtime(self):
        tz = pytz.timezone('America/Bogota')
        now = datetime.now(tz)
        # Format: YYYY-MM-DDTHH:MM:SS-05:00
        return now.strftime("%Y-%m-%dT%H:%M:%S") + "-05:00"

    def _generate_signature_ref0(self, data_xml_document, document_repository, password):
        template_basic_data_fe_xml = data_xml_document.encode()
        template_basic_data_fe_xml = etree.tostring(
            etree.fromstring(template_basic_data_fe_xml),
            method="c14n",
            exclusive=False, # Must be False for DIAN
            with_comments=False,
            inclusive_ns_prefixes=None,
        )
        data_xml_sha256 = hashlib.new("sha256", template_basic_data_fe_xml)
        data_xml_digest = data_xml_sha256.digest()
        return base64.b64encode(data_xml_digest).decode()

    def _generate_signature_ref1(self, data_xml_keyinfo_generate, document_repository, password):
        data_xml_keyinfo_generate = etree.tostring(
            etree.fromstring(data_xml_keyinfo_generate.encode()), method="c14n"
        )
        data_xml_keyinfo_sha256 = hashlib.new("sha256", data_xml_keyinfo_generate)
        return base64.b64encode(data_xml_keyinfo_sha256.digest()).decode()

    def _generate_signature_ref2(self, data_xml_SignedProperties_generate):
        data_xml_SignedProperties_c14n = etree.tostring(
            etree.fromstring(data_xml_SignedProperties_generate.encode()), method="c14n"
        )
        data_xml_SignedProperties_sha256 = hashlib.new("sha256", data_xml_SignedProperties_c14n)
        return base64.b64encode(data_xml_SignedProperties_sha256.digest()).decode()

    def _generate_SignatureValue(self, data_xml_SignedInfo_generate):
        data_xml_SignatureValue_c14n = etree.tostring(
            etree.fromstring(data_xml_SignedInfo_generate.encode()),
            method="c14n",
            exclusive=False,
            with_comments=False,
        )
        key = self.get_key()
        try:
            signature = crypto.sign(
                key, data_xml_SignatureValue_c14n, "sha256"
            )
        except Exception as ex:
             # Try using cryptography lib if pyopenssl fails or is different object
             try:
                 private_key = self.get_private_key_obj()
                 signature = private_key.sign(
                    data_xml_SignatureValue_c14n,
                    padding.PKCS1v15(),
                    hashes.SHA256()
                 )
             except Exception as e2:
                raise UserError(tools.ustr(ex))

        return base64.b64encode(signature).decode()

    def _update_signature(
        self,
        template_signature_data_xml,
        data_xml_signature_ref_zero,
        data_public_certificate_base,
        data_xml_keyinfo_base,
        data_xml_politics,
        data_xml_SignedProperties_base,
        data_xml_SigningTime,
        dian_constants,
        data_xml_SignatureValue,
        data_constants_document,
    ):
        return template_signature_data_xml % {
            "data_xml_signature_ref_zero": data_xml_signature_ref_zero,
            "data_public_certificate_base": data_public_certificate_base,
            "data_xml_keyinfo_base": data_xml_keyinfo_base,
            "data_xml_politics": data_xml_politics,
            "data_xml_SignedProperties_base": data_xml_SignedProperties_base,
            "data_xml_SigningTime": data_xml_SigningTime,
            "CertDigestDigestValue": dian_constants["CertDigestDigestValue"],
            "IssuerName": dian_constants["IssuerName"],
            "SerialNumber": dian_constants["SerialNumber"],
            "SignatureValue": data_xml_SignatureValue,
            "identifier": data_constants_document["identifier"],
            "identifierkeyinfo": data_constants_document["identifierkeyinfo"],
        }
    
    def _template_signature_data_xml(self):
        return """
<ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#" Id="xmldsig-%(identifier)s">
<ds:SignedInfo>
<ds:CanonicalizationMethod Algorithm="http://www.w3.org/TR/2001/REC-xml-c14n-20010315"/>
<ds:SignatureMethod Algorithm="http://www.w3.org/2001/04/xmldsig-more#rsa-sha256"/>
<ds:Reference Id="xmldsig-%(identifier)s-ref0" URI="">
<ds:Transforms>
<ds:Transform Algorithm="http://www.w3.org/2000/09/xmldsig#enveloped-signature"/>
</ds:Transforms>
<ds:DigestMethod Algorithm="http://www.w3.org/2001/04/xmlenc#sha256"/>
<ds:DigestValue>%(data_xml_signature_ref_zero)s</ds:DigestValue>
</ds:Reference>
<ds:Reference Id="xmldsig-%(identifier)s-ref1" URI="#xmldsig-%(identifier)s-keyinfo">
<ds:DigestMethod Algorithm="http://www.w3.org/2001/04/xmlenc#sha256"/>
<ds:DigestValue><ds:DigestValue/></ds:DigestValue>
</ds:Reference>
<ds:Reference Id="xmldsig-%(identifier)s-ref2" URI="#xmldsig-%(identifier)s-signedprops">
<ds:DigestMethod Algorithm="http://www.w3.org/2001/04/xmlenc#sha256"/>
<ds:DigestValue><ds:DigestValue/></ds:DigestValue>
</ds:Reference>
</ds:SignedInfo>
<ds:SignatureValue Id="xmldsig-%(identifier)s-sigvalue"/>
<ds:KeyInfo Id="xmldsig-%(identifier)s-keyinfo">
<ds:X509Data>
<ds:X509Certificate>%(data_public_certificate_base)s</ds:X509Certificate>
</ds:X509Data>
</ds:KeyInfo>
<ds:Object>
<xades:QualifyingProperties xmlns:xades="http://uri.etsi.org/01903/v1.3.2#" xmlns:xades141="http://uri.etsi.org/01903/v1.4.1#" Target="#xmldsig-%(identifier)s">
<xades:SignedProperties Id="xmldsig-%(identifier)s-signedprops">
<xades:SignedSignatureProperties>
<xades:SigningTime>%(data_xml_SigningTime)s</xades:SigningTime>
<xades:SigningCertificate>
<xades:Cert>
<xades:CertDigest>
<ds:DigestMethod Algorithm="http://www.w3.org/2001/04/xmlenc#sha256"/>
<ds:DigestValue>%(CertDigestDigestValue)s</ds:DigestValue>
</xades:CertDigest>
<xades:IssuerSerial>
<ds:X509IssuerName>%(IssuerName)s</ds:X509IssuerName>
<ds:X509SerialNumber>%(SerialNumber)s</ds:X509SerialNumber>
</xades:IssuerSerial>
</xades:Cert>
</xades:SigningCertificate>
<xades:SignaturePolicyIdentifier>
<xades:SignaturePolicyId>
<xades:SigPolicyId>
<xades:Identifier>https://facturaelectronica.dian.gov.co/politicadefirma/v2/politicadefirmav2.pdf</xades:Identifier>
<xades:Description/>
</xades:SigPolicyId>
<xades:SigPolicyHash>
<ds:DigestMethod Algorithm="http://www.w3.org/2001/04/xmlenc#sha256"/>
<ds:DigestValue>%(data_xml_politics)s</ds:DigestValue>
</xades:SigPolicyHash>
</xades:SignaturePolicyId>
</xades:SignaturePolicyIdentifier>
<xades:SignerRole>
<xades:ClaimedRoles>
<xades:ClaimedRole>supplier</xades:ClaimedRole>
</xades:ClaimedRoles>
</xades:SignerRole>
</xades:SignedSignatureProperties>
</xades:SignedProperties>
</xades:QualifyingProperties>
</ds:Object>
</ds:Signature>
"""

    def get_key(self):
        company = self.env.company
        password = company.certificate_key_payroll
        try:
            archivo_key = base64.b64decode(company.certificate_file_payroll)
            # Try to return OpenSSL PKey object
            p12 = crypto.load_pkcs12(archivo_key, password.encode('utf-8'))
            return p12.get_privatekey()
        except Exception as ex:
             # Fallback to returning tuple for cryptography lib
             try:
                archivo_key = base64.b64decode(company.certificate_file_payroll)
                private_key, certificate, additional_certs = pkcs12.load_key_and_certificates(
                    archivo_key, 
                    password.encode('utf-8')
                )
                return private_key # Should be handled by caller
             except Exception as e2:
                raise UserError(tools.ustr(ex))
  
    def get_private_key_obj(self):
         # Helper to get cryptography private key object
        company = self.env.company
        password = company.certificate_key_payroll
        archivo_key = base64.b64decode(company.certificate_file_payroll)
        private_key, certificate, additional_certs = pkcs12.load_key_and_certificates(
            archivo_key, 
            password.encode('utf-8')
        )
        return private_key

    def _generate_CertDigestDigestValue(self):
        # We need the certificate object here
        company = self.env.company
        password = company.certificate_key_payroll
        archivo_key = base64.b64decode(company.certificate_file_payroll)
        p12 = crypto.load_pkcs12(archivo_key, password.encode('utf-8'))
        cert = p12.get_certificate()
        
        certificate = hashlib.sha256(
            crypto.dump_certificate(crypto.FILETYPE_ASN1, cert)
        )
        return base64.b64encode(certificate.digest()).decode()

    def _generate_cune(self, NumNE, FecGen, HorGen, ValDev, ValDed, ValTol, NitNIE, DocEmp, TipoXML, SoftwareID, PinID, TipoAmb):
        # CUNE = NumNE + FecGen + HorGen + ValDev + ValDed + ValTol + NitNIE + DocEmp + TipoXML + SoftwareID + PinID + TipoAmb
        cune_concat = "%s%s%s%s%s%s%s%s%s%s%s%s" % (
            NumNE, FecGen, HorGen, ValDev, ValDed, ValTol, NitNIE, DocEmp, TipoXML, SoftwareID, PinID, TipoAmb
        )
        return hashlib.sha384(cune_concat.encode()).hexdigest()
