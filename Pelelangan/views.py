from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from .models import BiddingMinat, RumahLelang, StaffTask, DataAsset, ArchiveMapping, SurveyFoto
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import json
from datetime import datetime
from django.core.cache import cache

# =====================================================
# VIEWS UNTUK ADMIN DASHBOARD (YANG SUDAH ADA)
# =====================================================

def login_admin(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Hardcoded untuk testing
        if username == 'mayang' and password == 'mayangsari':
            request.session['is_logged_in'] = True
            request.session['username'] = username
            return redirect('dashboard')
        else:
            messages.error(request, 'Username atau Password salah!')
    
    return render(request, 'administrator/loginadmin.html')

def dashboard(request):
    # Cek session biar yang belum login gak bisa akses dashboard
    if not request.session.get('is_logged_in'):
        return redirect('loginadmin')
    
    return render(request, 'administrator/dashboard.html')

def logout_admin(request):
    request.session.flush()
    return redirect('loginadmin')


# =====================================================
# API ENDPOINTS UNTUK STAFF TASKS
# =====================================================

@csrf_exempt
@require_http_methods(["GET", "POST"])
def staff_tasks_api(request):
    if request.method == "GET":
        # Ambil semua tugas, urutkan berdasarkan jam
        tasks = StaffTask.objects.all().order_by('jam')
        data = []
        for task in tasks:
            data.append({
                'id': task.id,
                'jam': task.jam.strftime('%H:%M'),
                'nama': task.nama,
                'jenis_tugas': task.jenis_tugas,
                'lokasi_berkas': task.lokasi_berkas,
                'status': task.status,
                'petugas': task.petugas,
            })
        return JsonResponse(data, safe=False)
    
    elif request.method == "POST":
        try:
            data = json.loads(request.body)
            task = StaffTask.objects.create(
                jam=data.get('jam'),
                nama=data.get('nama'),
                jenis_tugas=data.get('jenis_tugas'),
                lokasi_berkas=data.get('lokasi_berkas'),
                status=data.get('status', 'pending'),
                petugas=data.get('petugas'),
            )
            return JsonResponse({'success': True, 'id': task.id})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)


@csrf_exempt
@require_http_methods(["PUT", "DELETE"])
def staff_task_detail_api(request, id):
    try:
        task = StaffTask.objects.get(id=id)
    except StaffTask.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Task not found'}, status=404)
    
    if request.method == "PUT":
        try:
            data = json.loads(request.body)
            task.jam = data.get('jam', task.jam)
            task.nama = data.get('nama', task.nama)
            task.jenis_tugas = data.get('jenis_tugas', task.jenis_tugas)
            task.lokasi_berkas = data.get('lokasi_berkas', task.lokasi_berkas)
            task.status = data.get('status', task.status)
            task.petugas = data.get('petugas', task.petugas)
            task.save()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
    elif request.method == "DELETE":
        task.delete()
        return JsonResponse({'success': True})


# =====================================================
# API ENDPOINTS UNTUK DATA ASSETS
# =====================================================

@csrf_exempt
@require_http_methods(["GET", "POST"])
def data_assets_api(request):
    if request.method == "GET":
        from .models import NasabahMissing
        
        assets = DataAsset.objects.all().order_by('-created_at')
        
        nasabah_ids = [a.id_nasabah for a in assets if a.id_nasabah]
        existing_missing = set(
            NasabahMissing.objects.filter(id_nasabah__in=nasabah_ids)
            .values_list('id_nasabah', flat=True)
        )
        
        data = []
        for asset in assets:
            nasabah_nama = asset.nasabah_nama or asset.pemilik or asset.nama_properti or 'Nasabah'
            if nasabah_nama == '-' or nasabah_nama.strip() == '':
                nasabah_nama = asset.nama_properti or 'Nasabah'
            
            data.append({
                'id': asset.id,
                'no_asset': asset.no_asset,
                'jenis_asset': asset.jenis_asset,
                'nama_properti': asset.nama_properti,
                'lokasi': asset.lokasi,
                'luas_tanah': asset.luas_tanah,
                'luas_bangunan': asset.luas_bangunan,
                'harga_limit': str(asset.harga_limit),
                'jaminan': asset.jaminan,
                'status': asset.status,
                'pemilik': asset.pemilik,
                'id_nasabah': asset.id_nasabah,
                'nasabah_nama': nasabah_nama,
                'has_missing': asset.id_nasabah in existing_missing if asset.id_nasabah else False,
                'tahun_kredit': getattr(asset, 'tahun_kredit', 2026)  # <-- PASTIKAN INI ADA
            })
        
        return JsonResponse(data, safe=False)
    
    # ========== TAMBAHKAN KODE POST DI SINI ==========
    elif request.method == "POST":
        try:
            data = json.loads(request.body)
            
            # Generate ID Nasabah jika tidak ada
            id_nasabah = data.get('id_nasabah')
            if not id_nasabah:
                import hashlib
                from datetime import datetime
                raw = f"{data.get('pemilik')}_{datetime.now().timestamp()}"
                id_nasabah = 'NAS' + hashlib.md5(raw.encode()).hexdigest()[:6].upper()
            
            # Parsing harga_limit
            harga_limit_raw = data.get('harga_limit', 0)
            if isinstance(harga_limit_raw, str):
                harga_limit_raw = ''.join(filter(str.isdigit, harga_limit_raw))
            try:
                harga_limit = int(harga_limit_raw) if harga_limit_raw else 0
            except (ValueError, TypeError):
                harga_limit = 0
            
            # ========== AMBIL TAHUN KREDIT ==========
            tahun_kredit = data.get('tahun_kredit', 2026)
            # Validasi tahun
            if tahun_kredit not in [2021, 2022, 2023, 2024, 2025, 2026]:
                tahun_kredit = 2026
            # =======================================
            
            # Buat asset baru
            asset = DataAsset.objects.create(
                no_asset=data.get('no_asset', ''),
                jenis_asset=data.get('jenis_asset', 'rumah'),
                nama_properti=data.get('nama_properti', ''),
                lokasi=data.get('lokasi', ''),
                luas_tanah=data.get('luas_tanah', ''),
                luas_bangunan=data.get('luas_bangunan', ''),
                harga_limit=harga_limit,
                jaminan=data.get('jaminan', 'SHM'),
                pemilik=data.get('pemilik', ''),
                id_nasabah=id_nasabah,
                tahun_kredit=tahun_kredit,  # <-- TAMBAHKAN INI
                status='draft'  # Default draft, admin harus publish dulu
            )
            
            
            # ========== OTOMATIS BUAT MISSING DOCUMENT ==========
            try:
                from .models import NasabahMissing, DokumenChecklist
                
                # Daftar dokumen standar
                dokumen_list = [
                    'Sertifikat (SHM/HGB)',
                    'IMB/PBG',
                    'KTP/KK Debitur',
                    'PBB',
                    'NPWP',
                    'SKK',
                    'Perjanjian Kredit (PK)',
                    'Laporan Appraisal'
                ]
                
                # Buat nasabah di Missing Document
                nasabah_missing = NasabahMissing.objects.create(
                    id_nasabah=id_nasabah,
                    nama=data.get('pemilik', data.get('nama_properti', 'Nasabah')),
                    dokumen_list=dokumen_list
                )
                
                # Buat checklist untuk 12 bulan
                tahun = '2026'
                for bulan in range(1, 13):
                    bln = str(bulan).zfill(2)
                    jatuh_tempo = datetime.strptime(f'{tahun}-{bln}-15', '%Y-%m-%d').date()
                    
                    for dokumen in dokumen_list:
                        DokumenChecklist.objects.create(
                            nasabah=nasabah_missing,
                            tahun=tahun,
                            bulan=bln,
                            dokumen=dokumen,
                            status='kurang',
                            bayar='belum',
                            jatuh_tempo=jatuh_tempo,
                            catatan=''
                        )
                    
                    # Pembayaran
                    DokumenChecklist.objects.create(
                        nasabah=nasabah_missing,
                        tahun=tahun,
                        bulan=bln,
                        dokumen='_pembayaran',
                        status='belum',
                        bayar='belum',
                        jatuh_tempo=jatuh_tempo,
                        catatan=''
                    )
                
                print(f"✅ Missing document created for: {id_nasabah}")
                
            except Exception as e:
                print(f"⚠️ Warning: Gagal membuat missing document: {e}")
            
            # Hapus cache setelah menambah data
            cache.delete('data_assets_api_response')
            
            return JsonResponse({
                'success': True,
                'id': asset.id,
                'id_nasabah': id_nasabah,
                'message': f'Asset "{asset.nama_properti}" berhasil ditambahkan'
            })
            
        except json.JSONDecodeError as e:
            return JsonResponse({
                'success': False,
                'error': f'JSON tidak valid: {str(e)}'
            }, status=400)
        except Exception as e:
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
    
@csrf_exempt
@require_http_methods(["PUT", "DELETE"])
def data_asset_detail_api(request, id):
    try:
        asset = DataAsset.objects.get(id=id)
    except DataAsset.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Asset not found'}, status=404)
    
    if request.method == "PUT":
        try:
            data = json.loads(request.body)
            asset.no_asset = data.get('no_asset', asset.no_asset)
            asset.jenis_asset = data.get('jenis_asset', asset.jenis_asset)
            asset.nama_properti = data.get('nama_properti', asset.nama_properti)
            asset.lokasi = data.get('lokasi', asset.lokasi)
            asset.luas_tanah = data.get('luas_tanah', asset.luas_tanah)
            asset.luas_bangunan = data.get('luas_bangunan', asset.luas_bangunan)
            asset.harga_limit = data.get('harga_limit', asset.harga_limit)
            asset.jaminan = data.get('jaminan', asset.jaminan)
            asset.pemilik = data.get('pemilik', asset.pemilik)

            tahun_kredit = data.get('tahun_kredit')
            if tahun_kredit and tahun_kredit in [2021, 2022, 2023, 2024, 2025, 2026]:
                asset.tahun_kredit = tahun_kredit
                print(f"Updating tahun_kredit to: {tahun_kredit}") 

            asset.save()
            
            # Update juga missing document jika ada
            try:
                from .models import NasabahMissing
                nasabah = NasabahMissing.objects.filter(id_nasabah=asset.id_nasabah).first()
                if nasabah:
                    nasabah.nama = asset.pemilik or asset.nama_properti
                    nasabah.save()
            except:
                pass
            
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
    elif request.method == "DELETE":
        try:
            # Hapus missing document TERLEBIH DAHULU (cascade)
            from .models import NasabahMissing, DokumenChecklist
            if asset.id_nasabah:
                # Hapus semua checklist dokumen
                DokumenChecklist.objects.filter(nasabah_id=asset.id_nasabah).delete()
                # Hapus nasabah missing
                NasabahMissing.objects.filter(id_nasabah=asset.id_nasabah).delete()
            # Hapus asset
            asset.delete()
            return JsonResponse({'success': True, 'message': 'Asset dan data Missing Document berhasil dihapus'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)


# =====================================================
# API ENDPOINTS UNTUK ARCHIVE MAPPING
# =====================================================

@csrf_exempt
@require_http_methods(["GET", "POST"])
def archive_mapping_api(request):
    if request.method == "GET":
        archives = ArchiveMapping.objects.all().order_by('-created_at')
        data = []
        for archive in archives:
            data.append({
                'id': archive.id,
                'kode_arsip': archive.kode_arsip,
                'dokumen': archive.dokumen,
                'id_nasabah': archive.id_nasabah,
                'nama_nasabah': archive.nama_nasabah,
                'rak': archive.rak,
                'box': archive.box,
            })
        return JsonResponse(data, safe=False)
    
    elif request.method == "POST":
        try:
            data = json.loads(request.body)
            archive = ArchiveMapping.objects.create(
                kode_arsip=data.get('kode_arsip'),
                dokumen=data.get('dokumen'),
                id_nasabah=data.get('id_nasabah'),
                nama_nasabah=data.get('nama_nasabah'),
                rak=data.get('rak'),
                box=data.get('box'),
            )
            return JsonResponse({'success': True, 'id': archive.id})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)


@csrf_exempt
@require_http_methods(["PUT", "DELETE"])
def archive_mapping_detail_api(request, id):
    try:
        archive = ArchiveMapping.objects.get(id=id)
    except ArchiveMapping.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Archive not found'}, status=404)
    
    if request.method == "PUT":
        try:
            data = json.loads(request.body)
            archive.kode_arsip = data.get('kode_arsip', archive.kode_arsip)
            archive.dokumen = data.get('dokumen', archive.dokumen)
            archive.id_nasabah = data.get('id_nasabah', archive.id_nasabah)
            archive.nama_nasabah = data.get('nama_nasabah', archive.nama_nasabah)
            archive.rak = data.get('rak', archive.rak)
            archive.box = data.get('box', archive.box)
            archive.save()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
    elif request.method == "DELETE":
        archive.delete()
        return JsonResponse({'success': True})


# =====================================================
# API ENDPOINTS UNTUK SURVEY FOTO
# =====================================================

@csrf_exempt
@require_http_methods(["GET", "POST"])
def survey_foto_api(request):
    if request.method == "GET":
        surveys = SurveyFoto.objects.all().order_by('-tanggal_survey')
        data = []
        for survey in surveys:
            data.append({
                'id': survey.id,
                'nama_nasabah': survey.nama_nasabah,
                'lokasi_survey': survey.lokasi_survey,
                'tanggal_survey': survey.tanggal_survey.strftime('%Y-%m-%d'),
                'petugas': survey.petugas,
                'foto_path': survey.foto_path,
                'foto_base64': survey.foto_base64,
            })
        return JsonResponse(data, safe=False)
    
    elif request.method == "POST":
        try:
            data = json.loads(request.body)
            survey = SurveyFoto.objects.create(
                nama_nasabah=data.get('nama_nasabah'),
                lokasi_survey=data.get('lokasi_survey'),
                tanggal_survey=data.get('tanggal_survey'),
                petugas=data.get('petugas'),
                foto_path=data.get('foto_path', ''),
                foto_base64=data.get('foto_base64', ''),
            )
            return JsonResponse({'success': True, 'id': survey.id})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)


@csrf_exempt
@require_http_methods(["DELETE"])
def survey_foto_detail_api(request, id):
    try:
        survey = SurveyFoto.objects.get(id=id)
    except SurveyFoto.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Survey not found'}, status=404)
    
    if request.method == "DELETE":
        survey.delete()
        return JsonResponse({'success': True})


# =====================================================
# NASABAH DASHBOARD (PUBLIK) - SUDAH ADA
# =====================================================

def nasabah_dashboard(request):
    rumah_lelang = RumahLelang.objects.filter(status='aktif')
    return render(request, 'nasabah/dashboard.html', {'rumah_lelang': rumah_lelang})

def ajukan_minat(request):
    if request.method == 'POST':
        rumah_id = request.POST.get('rumah_id')
        nama = request.POST.get('nama')
        no_hp = request.POST.get('no_hp')
        ktp = request.POST.get('ktp')
        email = request.POST.get('email')
        catatan = request.POST.get('catatan', '')
        
        BiddingMinat.objects.create(
            rumah_id=rumah_id,
            nama=nama,
            no_hp=no_hp,
            ktp=ktp,
            email=email,
            catatan=catatan
        )
        
        return redirect('/nasabah/dashboard/?success=1')
    
    return redirect('/nasabah/dashboard/?error=1')

# =====================================================
# API ENDPOINTS UNTUK MISSING DOCUMENT
# =====================================================

@csrf_exempt
@require_http_methods(["GET"])
def missing_document_nasabah_api(request):
    """OPTIMIZED: Mendapatkan semua data nasabah untuk missing document (hanya 2 query!)"""
    try:
        from .models import NasabahMissing, DokumenChecklist
        from collections import defaultdict
    except ImportError:
        return JsonResponse({'error': 'Model NasabahMissing belum dibuat'}, status=500)
    
    tahun = request.GET.get('tahun', '2026')
    
    # 🔥 QUERY 1: Ambil semua nasabah (sekali jalan)
    nasabah_list = list(NasabahMissing.objects.all().values('id_nasabah', 'nama', 'dokumen_list'))
    
    if not nasabah_list:
        return JsonResponse([], safe=False)
    
    nasabah_ids = [n['id_nasabah'] for n in nasabah_list]
    
    # 🔥 QUERY 2: Ambil ALL checklist dalam 1 query (bukan per loop!)
    all_checklists = DokumenChecklist.objects.filter(
        nasabah_id__in=nasabah_ids,
        tahun=tahun
    ).values('nasabah_id', 'bulan', 'dokumen', 'status', 'bayar', 'tgl_bayar', 'jatuh_tempo')
    
    # Grouping hasil query di Python (lebih cepat)
    checklist_map = defaultdict(lambda: defaultdict(dict))
    for cl in all_checklists:
        nasabah_id = cl['nasabah_id']
        bulan = cl['bulan']
        dokumen = cl['dokumen']
        checklist_map[nasabah_id][bulan][dokumen] = cl
    
    # Build response
    result = []
    for nasabah in nasabah_list:
        nasabah_id = nasabah['id_nasabah']
        nasabah_data = {
            'id_nasabah': nasabah_id,
            'nama': nasabah['nama'],
            'dokumen_list': nasabah['dokumen_list'],
            'data_tahunan': {}
        }
        
        for bulan in range(1, 13):
            bln = str(bulan).zfill(2)
            bulan_data = {
                'dokumen': {},
                'bayar': 'belum',
                'tgl_bayar': '-',
                'jatuh_tempo': f'{tahun}-{bln}-15'
            }
            
            bulan_checklists = checklist_map.get(nasabah_id, {}).get(bln, {})
            
            # Loop dokumen nasabah (di Python, bukan ke database!)
            for dokumen in nasabah['dokumen_list']:
                doc_data = bulan_checklists.get(dokumen, {})
                bulan_data['dokumen'][dokumen] = doc_data.get('status', 'kurang')
            
            # Cek status pembayaran
            pembayaran = bulan_checklists.get('_pembayaran', {})
            bulan_data['bayar'] = pembayaran.get('bayar', 'belum')
            if pembayaran.get('tgl_bayar'):
                tgl = pembayaran['tgl_bayar']
                if hasattr(tgl, 'strftime'):
                    bulan_data['tgl_bayar'] = tgl.strftime('%Y-%m-%d')
            
            nasabah_data['data_tahunan'][bln] = bulan_data
        
        result.append(nasabah_data)
    
    return JsonResponse(result, safe=False)

@csrf_exempt
@require_http_methods(["POST"])
def missing_document_nasabah_create_api(request):
    """Menambahkan nasabah baru untuk missing document"""
    try:
        from .models import NasabahMissing, DokumenChecklist
    except ImportError:
        return JsonResponse({'error': 'Model NasabahMissing belum dibuat'}, status=500)
    
    try:
        data = json.loads(request.body)
        id_nasabah = data.get('id_nasabah')
        nama = data.get('nama')
        dokumen_list = data.get('dokumen_list', [])
        
        if not id_nasabah or not nama:
            return JsonResponse({'error': 'ID Nasabah dan Nama wajib diisi'}, status=400)
        
        if NasabahMissing.objects.filter(id_nasabah=id_nasabah).exists():
            return JsonResponse({'error': 'ID Nasabah sudah ada'}, status=400)
        
        if not dokumen_list:
            return JsonResponse({'error': 'Minimal satu dokumen harus dipilih'}, status=400)
        
        nasabah = NasabahMissing.objects.create(
            id_nasabah=id_nasabah,
            nama=nama,
            dokumen_list=dokumen_list
        )
        
        tahun = '2026'
        
        for bulan in range(1, 13):
            bln = str(bulan).zfill(2)
            jatuh_tempo = datetime.strptime(f'{tahun}-{bln}-15', '%Y-%m-%d').date()
            
            for dokumen in dokumen_list:
                DokumenChecklist.objects.create(
                    nasabah=nasabah,
                    tahun=tahun,
                    bulan=bln,
                    dokumen=dokumen,
                    status='kurang',
                    bayar='belum',
                    jatuh_tempo=jatuh_tempo,
                    catatan=''
                )
            
            DokumenChecklist.objects.create(
                nasabah=nasabah,
                tahun=tahun,
                bulan=bln,
                dokumen='_pembayaran',
                status='belum',
                bayar='belum',
                jatuh_tempo=jatuh_tempo,
                catatan=''
            )
        
        return JsonResponse({
            'success': True,
            'message': f'Nasabah {nama} berhasil ditambahkan',
            'data': {
                'id_nasabah': nasabah.id_nasabah,
                'nama': nasabah.nama,
                'dokumen_list': nasabah.dokumen_list
            }
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@csrf_exempt
@require_http_methods(["PUT"])
def missing_document_update_status_api(request):
    """Update status dokumen untuk semua bulan"""
    try:
        from .models import NasabahMissing, DokumenChecklist
    except ImportError:
        return JsonResponse({'error': 'Model NasabahMissing belum dibuat'}, status=500)
    
    try:
        data = json.loads(request.body)
        nasabah_id = data.get('nasabah_id')
        tahun = data.get('tahun', '2026')
        dokumen = data.get('dokumen')
        new_status = data.get('status')
        catatan = data.get('catatan', '')
        
        nasabah = NasabahMissing.objects.get(id_nasabah=nasabah_id)
        
        for bulan in range(1, 13):
            bln = str(bulan).zfill(2)
            DokumenChecklist.objects.update_or_create(
                nasabah=nasabah,
                tahun=tahun,
                bulan=bln,
                dokumen=dokumen,
                defaults={'status': new_status, 'catatan': catatan}
            )
        
        return JsonResponse({
            'success': True,
            'message': f'Status "{dokumen}" berhasil diupdate menjadi {new_status}'
        })
    except NasabahMissing.DoesNotExist:
        return JsonResponse({'error': 'Nasabah tidak ditemukan'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@csrf_exempt
@require_http_methods(["PUT"])
def missing_document_update_pembayaran_api(request):
    """Update status pembayaran untuk bulan tertentu"""
    try:
        from .models import NasabahMissing, DokumenChecklist
    except ImportError:
        return JsonResponse({'error': 'Model NasabahMissing belum dibuat'}, status=500)
    
    try:
        data = json.loads(request.body)
        nasabah_id = data.get('nasabah_id')
        tahun = data.get('tahun', '2026')
        bulan = data.get('bulan')
        bayar_status = data.get('bayar')
        
        nasabah = NasabahMissing.objects.get(id_nasabah=nasabah_id)
        
        DokumenChecklist.objects.update_or_create(
            nasabah=nasabah,
            tahun=tahun,
            bulan=bulan,
            dokumen='_pembayaran',
            defaults={
                'bayar': bayar_status,
                'status': bayar_status,
                'tgl_bayar': datetime.now().date() if bayar_status == 'lunas' else None
            }
        )
        
        message = f'Pembayaran bulan {bulan}/{tahun}: {"LUNAS" if bayar_status == "lunas" else "BELUM BAYAR"}'
        return JsonResponse({'success': True, 'message': message})
    except NasabahMissing.DoesNotExist:
        return JsonResponse({'error': 'Nasabah tidak ditemukan'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@csrf_exempt
@require_http_methods(["GET"])
def missing_document_get_catatan_api(request, id_nasabah, dokumen):
    """Mendapatkan catatan untuk dokumen tertentu"""
    try:
        from .models import DokumenChecklist
        import urllib.parse
        
        # Decode URL encoding
        dokumen_decoded = urllib.parse.unquote(dokumen)
        
        status_obj = DokumenChecklist.objects.filter(
            nasabah_id=id_nasabah,
            dokumen=dokumen_decoded
        ).first()
        
        catatan = status_obj.catatan if status_obj else ''
        return JsonResponse({'catatan': catatan})
    except Exception as e:
        print(f"Error: {e}")
        return JsonResponse({'catatan': ''})


@csrf_exempt
@require_http_methods(["DELETE"])
def missing_document_nasabah_delete_api(request, id_nasabah):
    """Menghapus nasabah dan semua datanya"""
    try:
        from .models import NasabahMissing, DokumenChecklist
        
        nasabah = NasabahMissing.objects.get(id_nasabah=id_nasabah)
        nama = nasabah.nama
        
        # Hapus checklist terlebih dahulu
        DokumenChecklist.objects.filter(nasabah=nasabah).delete()
        # Hapus nasabah
        nasabah.delete()
        
        return JsonResponse({
            'success': True, 
            'message': f'Nasabah {nama} berhasil dihapus'
        })
    except NasabahMissing.DoesNotExist:
        return JsonResponse({'error': 'Nasabah tidak ditemukan'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)
    
# =====================================================
# API UNTUK ASSET REKOMENDASI (SHOW KE NASABAH)
# =====================================================

@csrf_exempt
@require_http_methods(["GET", "POST"])
def asset_rekomendasi_api(request):
    """API untuk mendapatkan dan menambah asset rekomendasi"""
    
    if request.method == "GET":
        # GET semua asset rekomendasi yang aktif
        from .models import AssetRekomendasi
        
        status = request.GET.get('status', 'aktif')
        rekomendasi = AssetRekomendasi.objects.filter(status=status).select_related('asset')
        
        data = []
        for rek in rekomendasi:
            data.append({
                'id': rek.id,
                'asset_id': rek.asset.id,
                'nama_properti': rek.asset.nama_properti,
                'lokasi': rek.asset.lokasi,
                'luas_tanah': rek.asset.luas_tanah,
                'luas_bangunan': rek.asset.luas_bangunan,
                'harga_limit': str(rek.asset.harga_limit),
                'jaminan': rek.asset.jaminan,
                'pemilik': rek.asset.pemilik,
                'id_nasabah': rek.asset.id_nasabah,
                'rekomendasi_oleh': rek.rekomendasi_oleh,
                'tanggal_rekomendasi': rek.tanggal_rekomendasi.strftime('%Y-%m-%d %H:%M:%S'),
                'prioritas': rek.prioritas,
                'catatan': rek.catatan,
                'status': rek.status,
                'is_shown_to_nasabah': asset.is_shown_to_nasabah,
            })
        
        return JsonResponse({'success': True, 'data': data})
    
    elif request.method == "POST":
        # POST untuk menambah asset rekomendasi (dari admin saat klik SHOW)
        try:
            from .models import AssetRekomendasi
            
            data = json.loads(request.body)
            asset_id = data.get('asset_id')
            rekomendasi_oleh = data.get('rekomendasi_oleh', 'Admin')
            prioritas = data.get('prioritas', 0)
            catatan = data.get('catatan', '')
            
            # Cek apakah asset ada
            try:
                asset = DataAsset.objects.get(id=asset_id)
            except DataAsset.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Asset tidak ditemukan'}, status=404)
            
            # Cek apakah sudah pernah direkomendasikan
            existing = AssetRekomendasi.objects.filter(asset=asset, status='aktif').first()
            if existing:
                return JsonResponse({
                    'success': True, 
                    'message': 'Asset sudah pernah direkomendasikan',
                    'data': {'id': existing.id}
                })
            
            # Buat rekomendasi baru
            rekomendasi = AssetRekomendasi.objects.create(
                asset=asset,
                rekomendasi_oleh=rekomendasi_oleh,
                prioritas=prioritas,
                catatan=catatan,
                status='aktif'
            )
            
            return JsonResponse({
                'success': True,
                'message': f'Asset "{asset.nama_properti}" berhasil direkomendasikan ke nasabah',
                'data': {
                    'id': rekomendasi.id,
                    'asset_id': asset.id,
                    'nama_properti': asset.nama_properti
                }
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)


@csrf_exempt
@require_http_methods(["PUT", "DELETE"])
def asset_rekomendasi_detail_api(request, id):
    """API untuk update atau hapus asset rekomendasi"""
    
    try:
        from .models import AssetRekomendasi
        rekomendasi = AssetRekomendasi.objects.get(id=id)
    except Exception as e:
        return JsonResponse({'success': False, 'error': 'Rekomendasi tidak ditemukan'}, status=404)
    
    if request.method == "PUT":
        try:
            data = json.loads(request.body)
            
            if 'status' in data:
                rekomendasi.status = data['status']
            if 'prioritas' in data:
                rekomendasi.prioritas = data['prioritas']
            if 'catatan' in data:
                rekomendasi.catatan = data['catatan']
            
            rekomendasi.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Rekomendasi berhasil diupdate'
            })
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
    elif request.method == "DELETE":
        rekomendasi.delete()
        return JsonResponse({
            'success': True,
            'message': 'Rekomendasi berhasil dihapus'
        })


@csrf_exempt
@require_http_methods(["POST"])
def asset_show_to_nasabah(request, asset_id):
    """
    Endpoint untuk menampilkan asset ke dashboard nasabah
    Dipanggil saat admin klik tombol SHOW
    """
    try:
        from .models import AssetRekomendasi
        
        # Cek apakah asset ada
        try:
            asset = DataAsset.objects.get(id=asset_id)
        except DataAsset.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Asset tidak ditemukan'}, status=404)
        
        # Cek apakah sudah pernah direkomendasikan
        existing = AssetRekomendasi.objects.filter(asset=asset, status='aktif').first()
        
        if not existing:
            # Buat rekomendasi baru
            rekomendasi = AssetRekomendasi.objects.create(
                asset=asset,
                rekomendasi_oleh='Admin',
                prioritas=1,  # Prioritas tinggi
                catatan=f'Direkomendasikan pada {datetime.now().strftime("%d/%m/%Y %H:%M")}',
                status='aktif'
            )
            rekomendasi_id = rekomendasi.id
        else:
            rekomendasi_id = existing.id
        
        # Data yang akan dikirim ke dashboard nasabah
        asset_data = {
            'id': asset.id,
            'id_asset': asset.id_asset,
            'rekomendasi_id': rekomendasi_id,
            'nama_properti': asset.nama_properti,
            'lokasi': asset.lokasi,
            'luas_tanah': asset.luas_tanah,
            'luas_bangunan': asset.luas_bangunan,
            'harga_limit': str(asset.harga_limit),
            'jaminan': asset.jaminan,
            'pemilik': asset.pemilik,
            'id_nasabah': asset.id_nasabah,
            'nasabah_nama': asset.nasabah_nama or asset.pemilik,
            'tanggal_rekomendasi': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        return JsonResponse({
            'success': True,
            'message': f'Asset "{asset.nama_properti}" berhasil ditampilkan ke dashboard nasabah',
            'data': asset_data
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
# =====================================================
# ENDPOINT UNTUK SHOW/HIDE ASSET KE NASABAH
# =====================================================

# Di Pelelangan/views.py

@csrf_exempt
@require_http_methods(["GET"])
def asset_get_shown_to_nasabah(request):
    try:
        # Debug: tampilkan semua asset
        all_assets = DataAsset.objects.all()
        print(f"DEBUG: Total all assets: {all_assets.count()}")
        for a in all_assets:
            print(f"  - ID: {a.id}, Nama: {a.nama_properti}, is_shown: {a.is_shown_to_nasabah}, status: {a.status}")
        
        # Ambil asset yang ditampilkan
        assets = DataAsset.objects.filter(
            is_shown_to_nasabah=True, 
            status='aktif'
        ).order_by('-shown_at')
        
        print(f"DEBUG: Filtered assets with is_shown=True: {assets.count()}")
        
        data = []
        for asset in assets:
            data.append({
                'id': asset.id,
                'nama_properti': asset.nama_properti,
                'lokasi': asset.lokasi,
                'luas_tanah': asset.luas_tanah,
                'luas_bangunan': asset.luas_bangunan,
                'harga_limit': str(asset.harga_limit),
                'jaminan': asset.jaminan,
                'pemilik': asset.pemilik,
            })
        
        return JsonResponse({'success': True, 'data': data})
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def asset_toggle_show_to_nasabah(request, asset_id):
    """
    Endpoint untuk toggle show/hide asset ke nasabah
    Tombol SHOW di admin akan memanggil ini
    """
    try:
        from django.utils import timezone
        
        asset = DataAsset.objects.get(id=asset_id)
        
        # Toggle status
        if asset.is_shown_to_nasabah:
            asset.is_shown_to_nasabah = False
            asset.shown_at = None
            message = f'Asset "{asset.nama_properti}" disembunyikan dari dashboard nasabah'
        else:
            asset.is_shown_to_nasabah = True
            asset.shown_at = timezone.now()
            message = f'Asset "{asset.nama_properti}" ditampilkan ke dashboard nasabah'
        
        asset.save()
        
        return JsonResponse({
            'success': True,
            'message': message,
            'data': {
                'id': asset.id,
                'nama_properti': asset.nama_properti,
                'is_shown_to_nasabah': asset.is_shown_to_nasabah,
                'shown_at': asset.shown_at.strftime('%Y-%m-%d %H:%M:%S') if asset.shown_at else None
            }
        })
        
    except DataAsset.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Asset tidak ditemukan'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)
# Tambahkan di bagian akhir views.py, sebelum file ditutup

# =====================================================
# NASABAH DASHBOARD VIEWS (REALTIME) - LENGKAP
# =====================================================

def nasabah_dashboard(request):
    """Halaman utama nasabah dengan data realtime"""
    return render(request, 'nasabah/dashboard.html')

@csrf_exempt
@require_http_methods(["GET"])
def nasabah_get_assets_api(request):
    """
    API untuk mendapatkan semua asset yang ditampilkan ke nasabah
    Hanya mengembalikan asset dengan is_shown_to_nasabah = True
    """
    try:
        assets = DataAsset.objects.filter(
            is_shown_to_nasabah=True,
            status='aktif'
        ).order_by('-shown_at')
        
        data = []
        for asset in assets:
            # Konversi harga ke integer jika string
            harga = asset.harga_limit
            if isinstance(harga, str):
                harga = int(''.join(filter(str.isdigit, harga))) if harga else 0
            
            data.append({
                'id': asset.id,
                'no_asset': asset.no_asset,
                'jenis_asset': asset.jenis_asset,
                'nama_properti': asset.nama_properti,
                'lokasi': asset.lokasi,
                'luas_tanah': asset.luas_tanah,
                'luas_bangunan': asset.luas_bangunan,
                'harga_limit': formatRupiahHelper(harga),
                'harga_limit_numeric': harga,
                'jaminan': asset.jaminan,
                'pemilik': asset.pemilik,
                'id_nasabah': asset.id_nasabah,
                'nasabah_nama': asset.nasabah_nama or asset.pemilik,
                'shown_at': asset.shown_at.strftime('%Y-%m-%d %H:%M:%S') if asset.shown_at else None,
                'deskripsi': getattr(asset, 'deskripsi', 'Properti ini tersedia untuk lelang. Hubungi tim kami untuk informasi lebih lanjut.'),
            })
        
        return JsonResponse({
            'success': True,
            'data': data,
            'total': len(data)
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False, 
            'error': str(e)
        }, status=500)

def formatRupiahHelper(angka):
    """Helper function untuk format rupiah"""
    try:
        return f"Rp {int(angka):,}".replace(',', '.')
    except:
        return f"Rp {angka}"

@csrf_exempt
@require_http_methods(["GET"])
def nasabah_get_asset_detail_api(request, asset_id):
    """API untuk mendapatkan detail asset berdasarkan ID"""
    try:
        asset = DataAsset.objects.get(
            id=asset_id, 
            is_shown_to_nasabah=True,
            status='aktif'
        )
        
        # Ambil foto survey jika ada
        foto_survey = []
        try:
            from .models import SurveyFoto
            surveys = SurveyFoto.objects.filter(
                nama_nasabah__icontains=asset.nasabah_nama or asset.pemilik
            )[:5]
            for survey in surveys:
                if survey.foto_base64:
                    foto_survey.append(survey.foto_base64)
                elif survey.foto_path:
                    foto_survey.append(survey.foto_path)
        except:
            pass
        
        # Konversi harga
        harga = asset.harga_limit
        if isinstance(harga, str):
            harga = int(''.join(filter(str.isdigit, harga))) if harga else 0
        
        data = {
            'id': asset.id,
            'no_asset': asset.no_asset,
            'jenis_asset': asset.jenis_asset,
            'nama_properti': asset.nama_properti,
            'lokasi': asset.lokasi,
            'luas_tanah': asset.luas_tanah,
            'luas_bangunan': asset.luas_bangunan,
            'harga_limit': formatRupiahHelper(harga),
            'harga_limit_numeric': harga,
            'jaminan': asset.jaminan,
            'pemilik': asset.pemilik,
            'id_nasabah': asset.id_nasabah,
            'nasabah_nama': asset.nasabah_nama or asset.pemilik,
            'deskripsi': getattr(asset, 'deskripsi', 'Properti ini tersedia untuk lelang. Hubungi tim kami untuk informasi lebih lanjut.'),
            'foto_survey': foto_survey,
            'status': asset.status,
            'shown_at': asset.shown_at.strftime('%Y-%m-%d %H:%M:%S') if asset.shown_at else None
        }
        
        return JsonResponse({'success': True, 'data': data})
        
    except DataAsset.DoesNotExist:
        return JsonResponse({
            'success': False, 
            'error': 'Asset tidak ditemukan atau tidak tersedia untuk lelang'
        }, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def nasabah_submit_minat_api(request):
    """
    API untuk menyimpan minat nasabah terhadap asset
    """
    try:
        data = json.loads(request.body)
        
        asset_id = data.get('asset_id')
        nama = data.get('nama', '').strip()
        email = data.get('email', '').strip()
        no_telepon = data.get('no_telepon', '').strip()
        catatan = data.get('catatan', '')
        ktp = data.get('ktp', '')
        
        # Validasi
        if not asset_id:
            return JsonResponse({'success': False, 'error': 'ID Asset tidak ditemukan'}, status=400)
        if not nama:
            return JsonResponse({'success': False, 'error': 'Nama lengkap wajib diisi'}, status=400)
        if not email:
            return JsonResponse({'success': False, 'error': 'Email wajib diisi'}, status=400)
        if not no_telepon:
            return JsonResponse({'success': False, 'error': 'Nomor telepon wajib diisi'}, status=400)
        
        # Validasi email
        if '@' not in email or '.' not in email:
            return JsonResponse({'success': False, 'error': 'Email tidak valid'}, status=400)
        
        # Cek apakah asset ada
        try:
            asset = DataAsset.objects.get(id=asset_id)
        except DataAsset.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Asset tidak ditemukan'}, status=404)
        
        # Simpan ke model BiddingMinat
        minat = BiddingMinat.objects.create(
            rumah_id=asset_id,
            nama=nama,
            no_hp=no_telepon,
            ktp=ktp,
            email=email,
            catatan=f"Asset: {asset.nama_properti}\nLokasi: {asset.lokasi}\n\n{catatan}" if catatan else f"Asset: {asset.nama_properti}\nLokasi: {asset.lokasi}"
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Minat Anda telah kami terima. Tim BNI akan menghubungi Anda dalam 1x24 jam.',
            'data': {
                'id': minat.id,
                'asset_nama': asset.nama_properti
            }
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Data JSON tidak valid'}, status=400)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def nasabah_check_minat_status_api(request, email):
    """API untuk mengecek status minat nasabah berdasarkan email"""
    try:
        minat_list = BiddingMinat.objects.filter(email=email).order_by('-created_at')
        
        data = []
        for minat in minat_list:
            # Ambil nama asset
            asset_nama = '-'
            try:
                asset = DataAsset.objects.get(id=minat.rumah_id)
                asset_nama = asset.nama_properti
            except:
                pass
            
            data.append({
                'id': minat.id,
                'asset_nama': asset_nama,
                'tanggal': minat.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'status': 'Diproses',
                'no_hp': minat.no_hp
            })
        
        return JsonResponse({'success': True, 'data': data})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
@csrf_exempt
@require_http_methods(["GET"])
def force_update_all_assets(request):
    """Endpoint sementara untuk update semua asset"""
    try:
        from django.utils import timezone
        updated = DataAsset.objects.all().update(
            is_shown_to_nasabah=True,
            shown_at=timezone.now(),
            status='aktif'
        )
        return JsonResponse({
            'success': True,
            'message': f'{updated} asset telah diupdate',
            'total_updated': updated
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})
    
# Di file views.py, tambahkan endpoint untuk publish/unpublish
@csrf_exempt
def publish_asset(request, asset_id):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            new_status = data.get('status', 'publish')
            
            asset = DataAsset.objects.get(id=asset_id)
            asset.status = new_status
            asset.is_shown_to_nasabah = (new_status == 'publish')
            
            from django.utils import timezone
            if new_status == 'publish' and not asset.shown_at:
                asset.shown_at = timezone.now()
            
            asset.save()
            
            # 🔥 HAPUS CACHE AGAR LANGSUNG TERLIHAT
            from django.core.cache import cache
            cache.delete('data_assets_api_response')
            cache.delete('nasabah_assets_response')  # Jika ada cache nasabah
            
            return JsonResponse({
                'success': True,
                'message': 'Asset berhasil dipublish ke dashboard nasabah' if new_status == 'publish' else 'Asset disembunyikan dari dashboard nasabah',
                'data': {
                    'id': asset.id,
                    'status': asset.status,
                    'is_shown_to_nasabah': asset.is_shown_to_nasabah
                }
            })
        except DataAsset.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Asset tidak ditemukan'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)

# Tambahkan fungsi hide_asset di sini (setelah publish_asset)
@csrf_exempt
def hide_asset(request, asset_id):
    """
    Endpoint untuk menyembunyikan asset dari dashboard nasabah
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            new_status = data.get('status', 'draft')
            
            asset = DataAsset.objects.get(id=asset_id)
            asset.status = new_status
            asset.is_shown_to_nasabah = False  # Pastikan False untuk hide
            asset.shown_at = None  # Hapus waktu ditampilkan
            
            asset.save()
            
            # 🔥 HAPUS CACHE AGAR LANGSUNG TERLIHAT
            from django.core.cache import cache
            cache.delete('data_assets_api_response')
            cache.delete('nasabah_assets_response')
            
            return JsonResponse({
                'success': True,
                'message': f'Asset "{asset.nama_properti}" disembunyikan dari dashboard nasabah',
                'data': {
                    'id': asset.id,
                    'status': asset.status,
                    'is_shown_to_nasabah': asset.is_shown_to_nasabah
                }
            })
        except DataAsset.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Asset tidak ditemukan'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)

# =====================================================
# API UNTUK PIE CHART (PENGAMBILAN KREDIT PER TAHUN)
# =====================================================

@csrf_exempt
@require_http_methods(["GET"])
def kredit_per_tahun_api(request):
    """
    API untuk mendapatkan data pengambilan kredit per tahun
    BERDASARKAN SEMUA ASSET (termasuk draft), karena ini pengambilan kredit internal
    """
    try:
        from django.db.models import Count
        
        # AMBIL SEMUA ASSET (tidak filter status)
        assets = DataAsset.objects.all()
        
        # Tahun yang tersedia (2021-2026)
        available_years = [2021, 2022, 2023, 2024, 2025, 2026]
        
        # Hitung jumlah asset per tahun berdasarkan tahun_kredit
        data_per_tahun = {}
        for year in available_years:
            count = assets.filter(tahun_kredit=year).count()
            data_per_tahun[year] = count
        
        # Format response
        labels = [str(y) for y in available_years]
        values = [data_per_tahun[y] for y in available_years]
        
        # Hitung statistik
        total = sum(values)
        
        # Rata-rata (hanya tahun yang ada datanya)
        years_with_data = [v for v in values if v > 0]
        avg = round(total / len(years_with_data), 1) if years_with_data else 0
        
        # Tahun tertinggi
        if max(values) > 0:
            max_index = values.index(max(values))
            tahun_tertinggi = labels[max_index]
            nilai_tertinggi = max(values)
        else:
            tahun_tertinggi = '-'
            nilai_tertinggi = 0
        
        # Tren 2024 → 2025
        tren = '0%'
        try:
            idx_2024 = labels.index('2024')
            idx_2025 = labels.index('2025')
            prev = values[idx_2024]
            last = values[idx_2025]
            if prev > 0:
                persen = ((last - prev) / prev) * 100
                tren = f"{persen:+.1f}%"
            elif last > 0:
                tren = f"+{last*100}%"
        except (ValueError, IndexError):
            pass
        
        print(f"Pie Chart (Semua Asset) - Total: {total}, Per Tahun: {dict(zip(labels, values))}")
        
        return JsonResponse({
            'success': True,
            'data': {
                'labels': labels,
                'values': values,
                'total': total,
                'rata_rata': f"{avg}",
                'tahun_tertinggi': tahun_tertinggi,
                'nilai_tertinggi': nilai_tertinggi,
                'tren': tren
            }
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
    
# =====================================================
# API UNTUK STATISTIK PERLELANGAN (BERDASARKAN ASSET YANG DIPUBLISH)
# =====================================================

@csrf_exempt
@require_http_methods(["GET"])
def statistik_lelang_api(request):
    """
    API untuk mendapatkan data statistik perlelangan
    HANYA menghitung asset yang sudah dipublish (status='publish')
    """
    try:
        from django.db.models import Count, Sum
        from datetime import datetime
        
        periode = request.GET.get('periode', 'month')
        
        # HANYA ASSET DENGAN STATUS PUBLISH
        assets = DataAsset.objects.filter(status='publish')
        
        current_year = datetime.now().year
        
        if periode == 'month':
            labels = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
            nilai_lelang = []
            jumlah_lelang = []
            
            for bulan in range(1, 13):
                # Filter berdasarkan shown_at (kapan dipublish ke nasabah)
                bulan_assets = assets.filter(shown_at__year=current_year, shown_at__month=bulan)
                total_nilai = bulan_assets.aggregate(total=Sum('harga_limit'))['total'] or 0
                total_jumlah = bulan_assets.count()
                
                nilai_lelang.append(int(total_nilai / 1_000_000))
                jumlah_lelang.append(total_jumlah)
            
            # Tampilkan 6 bulan terakhir
            labels = labels[-6:]
            nilai_lelang = nilai_lelang[-6:]
            jumlah_lelang = jumlah_lelang[-6:]
            
        else:  # year
            labels = []
            nilai_lelang = []
            jumlah_lelang = []
            
            for tahun in range(current_year - 4, current_year + 1):
                tahun_assets = assets.filter(shown_at__year=tahun)
                total_nilai = tahun_assets.aggregate(total=Sum('harga_limit'))['total'] or 0
                total_jumlah = tahun_assets.count()
                
                labels.append(str(tahun))
                nilai_lelang.append(int(total_nilai / 1_000_000))
                jumlah_lelang.append(total_jumlah)
        
        print(f"Bar Chart (Published Assets) - Periode: {periode}, Data: {dict(zip(labels, jumlah_lelang))}")
        
        return JsonResponse({
            'success': True,
            'data': {
                'labels': labels,
                'nilai_lelang': nilai_lelang,
                'jumlah_lelang': jumlah_lelang
            }
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)