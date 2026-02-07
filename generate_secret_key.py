import secrets

# Generate a secure SECRET_KEY for Flask
secret_key = secrets.token_hex(32)

print("=" * 60)
print("GENERATED SECRET_KEY FOR RENDER DEPLOYMENT")
print("=" * 60)
print(f"\nSECRET_KEY={secret_key}")
print("\n" + "=" * 60)
print("Copy the above line and add it to Render environment variables")
print("=" * 60)
