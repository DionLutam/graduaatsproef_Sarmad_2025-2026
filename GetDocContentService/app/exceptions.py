

#Base Exceptions


class WorkerError(Exception):
    #Base exception voor alle worker gerelateerde fouten.
    pass



# Database Exceptions


class DatabaseError(WorkerError):
    #Base exception voor database fouten.
    pass


class JobNotFoundError(DatabaseError):
    #Raised wanneer een job niet gevonden wordt.
    pass


class JobAlreadyProcessingError(DatabaseError):
    #Raised wanneer een job al in InProgress status is.
    pass



# Template Exceptions


class TemplateError(WorkerError):
    #Base exception voor template fouten.
    pass


class TemplateNotFoundError(TemplateError):
    #Raised wanneer een template niet gevonden wordt.
    pass


class TemplateInvalidError(TemplateError):
    #Raised wanneer een template invalide is.
    pass



# Payload Exceptions


class PayloadError(WorkerError):
    #Base exception voor payload fouten.
    pass


class PayloadInvalidError(PayloadError):
    #Raised wanneer payload JSON invalide is.
    pass


class PayloadValidationError(PayloadError):
    #Raised wanneer payload validatie faalt (lege velden).
    pass



# Mirth Client Exceptions


class MirthClientError(WorkerError):
    #Base exception voor Mirth client fouten.
    pass


class MirthTimeoutError(MirthClientError):
    #Raised wanneer Mirth niet binnen timeout reageert.
    pass


class MirthHTTPError(MirthClientError):
    #Raised bij HTTP fouten (4xx, 5xx).
    pass


class MirthConnectionError(MirthClientError):
    #Raised bij connectie fouten naar Mirth.
    pass


class MirthResponseError(MirthClientError):
    #Raised wanneer Mirth response niet geparsed kan worden.
    pass



# KMEHR Parser Exceptions


class KmehrParserError(WorkerError):
    #Base exception voor KMEHR parsing fouten.
    pass


class KmehrXMLInvalidError(KmehrParserError):
    #Raised wanneer KMEHR XML niet geparsed kan worden.
    pass


class KmehrContentNotFoundError(KmehrParserError):
    #Raised wanneer geen <lnk> content gevonden wordt in KMEHR.
    pass


class KmehrBase64InvalidError(KmehrParserError):
    #Raised wanneer base64 content invalide is.
    pass



# Configuration Exceptions


class ConfigurationError(WorkerError):
    #Base exception voor configuratie fouten.
    pass


class MirthURLNotConfiguredError(ConfigurationError):
    #Raised wanneer Mirth URL niet geconfigureerd is voor tasktype.
    pass
