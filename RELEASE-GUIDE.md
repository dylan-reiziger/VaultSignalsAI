# Release verification and signing plan

Pull-request CI builds the Windows ZIP on a fresh Windows runner, extracts it, checks the included notices and executable, and verifies the SHA-256 sidecar against the archive. This is a package smoke check; it is not a substitute for a human test on a separate clean Windows desktop.

The release archive is currently unsigned. Before public distribution:

1. Obtain an organisation-controlled Windows code-signing certificate and assign certificate ownership and renewal responsibility.
2. Keep the private key in an approved signing service or protected CI secret store; never commit certificates or keys.
3. Sign the executable and any installer using the organisation's approved signing tool and a trusted timestamp.
4. Verify the Authenticode signature on the signed executable, then build the ZIP and checksum from the verified release files.
5. Test the extracted, signed package on a separate clean Windows machine and record the Windows version, app version, and results.

Do not claim that a build is signed or clean-device tested until those checks have actually been completed. Obtain qualified, current legal and compliance advice before a UK public release.
