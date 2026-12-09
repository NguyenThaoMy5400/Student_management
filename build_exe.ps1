python manage.py collectstatic --noinput
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

pyinstaller --noconfirm --name QLDiemSV `
  --add-data "templates;templates" `
  --add-data "staticfiles;staticfiles" `
  --collect-submodules accounts `
  --collect-submodules catalog `
  --collect-submodules scores `
  --collect-submodules qldiem `
  --hidden-import MySQLdb `
  --hidden-import whitenoise.middleware `
  run_server.py
