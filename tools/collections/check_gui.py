import sys,os,json
from pathlib import Path
import tempfile
root=Path(sys.argv[1]).resolve()
output=Path(sys.argv[2]).resolve()
output.mkdir(parents=True,exist_ok=True)
store_home=tempfile.TemporaryDirectory()
os.environ['HOME']=store_home.name
os.environ.pop('DISPLAY',None)
os.environ.pop('DBUS_SESSION_BUS_ADDRESS',None)
os.environ['QT_QPA_PLATFORM']='offscreen'
os.environ['XDG_RUNTIME_DIR']=str(Path(store_home.name)/'run')
Path(os.environ['XDG_RUNTIME_DIR']).mkdir(mode=0o700)
sys.path.insert(0,str(root/'usr/lib/kokage-collections'))
os.chdir(output)
import preview
from preview import Q,G,W,Picker,HOME
from files import Browser
app=W.QApplication([])
print('Qt',Q.qVersion())
Q.QLocale.setDefault(Q.QLocale('ko_KR'))
translator=Q.QTranslator()
if hasattr(Q.QLibraryInfo,'path'):
    tr_dir=Q.QLibraryInfo.path(Q.QLibraryInfo.LibraryPath.TranslationsPath)
else:
    tr_dir=Q.QLibraryInfo.location(Q.QLibraryInfo.TranslationsPath)
if translator.load('qtbase_ko',tr_dir):
    app.installTranslator(translator)
G.QIcon.setThemeName('breeze')
G.QPixmapCache.setCacheLimit(32768)
store=HOME/'Pictures'
store.mkdir(parents=True,exist_ok=True)
for d in ['Desktop','Documents','Downloads','Music']:
 (HOME/d).mkdir(exist_ok=True)
for i in ['카메라','스크린샷','배경화면']:
 (store/i).mkdir(exist_ok=True)
import shutil
for f,n in zip(['lumen-dark','shizuku-dark','shizuku-light','lumen-light'],['미드나이트','사파이어','펄','실버']):
 shutil.copyfile(preview.SHARE/f'backgrounds/kokage/{f}.png',store/(n+'.png'))
def wait(ms):
 loop=Q.QEventLoop()
 Q.QTimer.singleShot(ms,loop.quit)
 loop.exec()
picker=Picker()
picker.show()
for family in ['lumen','shizuku']:
 for mode in ['light','dark']:
  picker.change(family,mode)
  wait(100)
  assert picker.grab().save(f'{family}-{mode}-picker.png')
  preview.azure.apply(mode,HOME,family=family,backend='kwin',wallpaper_policy='auto',preview=True)
  browser=Browser(store)
  browser.show()
  wait(600)
  t=browser.tab()
  print(family,mode,t.proxy.rowCount(t.grid.rootIndex()),t.path,flush=True)
  assert t.proxy.rowCount(t.grid.rootIndex())==7
  image=browser.model.folder.pixmap(72,72).toImage()
  assert not image.isNull() and image.pixelColor(image.width()//2,image.height()//2).alpha()>200, 'folder icon missing'
  positions=[]
  for row in range(7):
   idx=t.proxy.index(row,0,t.grid.rootIndex())
   if browser.model.isDir(t.proxy.mapToSource(idx)):
    icon=idx.data(Q.Qt.ItemDataRole.DecorationRole)
    assert icon and not icon.pixmap(72,72).isNull()
    positions.append(t.grid.visualRect(idx).width())
  assert len(positions)==3 and min(positions)>0
  print('PASS 3 visible folder icons',flush=True)
  assert browser.grab().save(f'{family}-{mode}-files.png')
  assert browser.count.text()=='7개 항목'
  assert all(browser.model.isDir(t.proxy.mapToSource(t.proxy.index(i,0,t.grid.rootIndex()))) for i in range(3))
  assert all(not b.icon().isNull() for b in browser.buttons.values())
  browser.edit_path()
  assert browser.location.selectedText()==str(store)
  browser.location.returnPressed.emit()
  assert browser.address.currentIndex()==0 and browser.tab().path==store
  browser.search.setText('사파이어')
  wait(150)
  print('filtered',t.proxy.rowCount(t.grid.rootIndex()), t.grid.rootIndex().isValid(),flush=True)
  assert t.proxy.rowCount(t.grid.rootIndex())==1
  t.grid.setCurrentIndex(t.proxy.index(0,0,t.grid.rootIndex()))
  browser.details.click()
  wait(300)
  assert t.selected()==store/'사파이어.png'
  assert browser.picture.pixmap() and not browser.picture.pixmap().isNull()
  browser.search.clear()
  browser.listed.click()
  browser.add()
  browser.tab().visit(store/'카메라')
  browser.go_back()
  assert browser.tab().path==store
  browser.close_tab(1)
  assert browser.tab()==t and browser.listed.isChecked()
  wait(70)
  assert browser.grab().save(f'{family}-{mode}-detail.png')
  browser.add()
  browser.tab().visit(store/'카메라')
  for n in range(5):
   preview.azure.apply('light' if n%2 else 'dark',HOME,family='lumen' if n%2 else 'shizuku',backend='kwin',preview=True)
   wait(80)
   assert browser.tabs.count()==2 and browser.tab().path==store/'카메라'
   assert t.selected()==store/'사파이어.png' and t.stack.currentIndex()==1
  browser.close()
  browser.deleteLater()
  wait(40)
print('PASS',flush=True)
