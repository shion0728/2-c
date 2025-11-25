from django.contrib.auth import get_user_model
User = get_user_model()
usernames = ['shion', 'しおん']
for username in usernames:
    u = User.objects.filter(username=username).first()
    if u:
        print('Deleting user:', username)
        u.delete()
    else:
        print('Not found:', username)
print('Remaining users:', [u.username for u in User.objects.all()])
