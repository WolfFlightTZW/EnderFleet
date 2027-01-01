"""Render oobeSystem for an offline Windows Server image copy.

The caller owns secure storage, ACLs, injection and deletion of the result.
Never log or commit the rendered XML.
"""
from xml.sax.saxutils import escape


def render_oobe(administrator_password: str, bootstrap_command: str) -> str:
    if not administrator_password or not bootstrap_command:
        raise ValueError("A generated password and reviewed bootstrap command are required")
    password = escape(administrator_password)
    command = escape(bootstrap_command)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<unattend xmlns="urn:schemas-microsoft-com:unattend">
 <settings pass="oobeSystem">
  <component name="Microsoft-Windows-International-Core" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
   <InputLocale>en-US</InputLocale><SystemLocale>en-US</SystemLocale><UILanguage>en-US</UILanguage><UserLocale>en-US</UserLocale>
  </component>
  <component name="Microsoft-Windows-Shell-Setup" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
   <UserAccounts><AdministratorPassword><Value>{password}</Value><PlainText>true</PlainText></AdministratorPassword></UserAccounts>
   <AutoLogon><Password><Value>{password}</Value><PlainText>true</PlainText></Password><Enabled>true</Enabled><LogonCount>1</LogonCount><Username>Administrator</Username></AutoLogon>
   <FirstLogonCommands><SynchronousCommand><Order>1</Order><CommandLine>{command}</CommandLine><Description>Configure scoped lab SSH</Description></SynchronousCommand></FirstLogonCommands>
   <OOBE><HideEULAPage>true</HideEULAPage><HideLocalAccountScreen>true</HideLocalAccountScreen><ProtectYourPC>3</ProtectYourPC></OOBE>
  </component>
 </settings>
</unattend>
"""
