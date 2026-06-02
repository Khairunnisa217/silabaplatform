from django.db import models
from django.db.models.signals import pre_delete
from django.dispatch import receiver

# =====================================================
# MODEL 1: RumahLelang
# =====================================================
class RumahLelang(models.Model):
    STATUS_CHOICES = [
        ('aktif', 'Aktif'),
        ('terjual', 'Terjual'),
    ]
    
    alamat = models.CharField(max_length=255)
    pemilik = models.CharField(max_length=100)
    tunggakan = models.DecimalField(max_digits=15, decimal_places=2)
    luas_tanah = models.FloatField(default=0)
    luas_bangunan = models.FloatField(default=0)
    foto = models.ImageField(upload_to='foto_rumah/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='aktif')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.alamat} - {self.pemilik}"


# =====================================================
# MODEL 2: BiddingMinat
# =====================================================
class BiddingMinat(models.Model):
    STATUS_CHOICES = [
        ('baru', 'Baru'),
        ('dihubungi', 'Sudah Dihubungi'),
        ('ditolak', 'Ditolak'),
        ('selesai', 'Selesai'),
    ]
    
    rumah = models.ForeignKey(RumahLelang, on_delete=models.CASCADE, related_name='bidding_minat')
    nama = models.CharField(max_length=100)
    no_hp = models.CharField(max_length=15)
    ktp = models.CharField(max_length=20)
    email = models.EmailField()
    catatan = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='baru')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.nama} - {self.rumah.alamat}"


# =====================================================
# MODEL 3: StaffTask
# =====================================================
class StaffTask(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('proses', 'Proses'),
        ('selesai', 'Selesai'),
    ]
    
    jam = models.TimeField()
    nama = models.CharField(max_length=100)
    jenis_tugas = models.CharField(max_length=100)
    lokasi_berkas = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    petugas = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'staff_tasks'
    
    def __str__(self):
        return f"{self.jam} - {self.nama}"


# =====================================================
# MODEL 4: DataAsset (DEFINISIKAN DULU SEBELUM SIGNAL)
# =====================================================
class DataAsset(models.Model):
    JENIS_CHOICES = [
        ('rumah', 'Rumah Tinggal'),
        ('tanah', 'Tanah Kosong'),
        ('ruko', 'Ruko'),
        ('apartemen', 'Apartemen'),
    ]
    
    JAMINAN_CHOICES = [
        ('SHM', 'SHM'),
        ('SHGB', 'SHGB'),
        ('HGB', 'HGB'),
    ]

    STATUS_CHOICES = [
        ('draft', 'Draft (Tidak Tampil di Nasabah)'),
        ('publish', 'Published (Tampil di Nasabah)'),
    ]
    
    no_asset = models.CharField(max_length=50, unique=True, blank=True, null=True)
    jenis_asset = models.CharField(max_length=20, choices=JENIS_CHOICES, default='rumah')
    nama_properti = models.CharField(max_length=200)
    lokasi = models.TextField()
    luas_tanah = models.CharField(max_length=50, blank=True, null=True)
    luas_bangunan = models.CharField(max_length=50, blank=True, null=True)
    harga_limit = models.DecimalField(max_digits=15, decimal_places=0)
    jaminan = models.CharField(max_length=20, choices=JAMINAN_CHOICES, default='SHM')
    
    # HANYA SATU FIELD STATUS (gunakan yang ini)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    
    pemilik = models.CharField(max_length=100, blank=True, null=True)
    id_nasabah = models.CharField(max_length=20, blank=True, null=True)
    nasabah_nama = models.CharField(max_length=200, blank=True, null=True)

    tahun_kredit = models.IntegerField(
        choices=[(2021, '2021'), (2022, '2022'), (2023, '2023'), (2024, '2024'), (2025, '2025'), (2026, '2026')],
        default=2026,
        help_text="Tahun pengambilan kredit"
    )
    
    # FIELD UNTUK KONTROL TAMPIL DI NASABAH
    is_shown_to_nasabah = models.BooleanField(default=False)
    shown_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'data_assets'
    
    def save(self, *args, **kwargs):
        import random
        from datetime import datetime
        
        if not self.id_nasabah:
            last_asset = DataAsset.objects.exclude(id_nasabah__isnull=True).exclude(id_nasabah='').order_by('-id').first()
            if last_asset and last_asset.id_nasabah:
                try:
                    last_num = int(last_asset.id_nasabah.replace('NAS', ''))
                    self.id_nasabah = f"NAS{str(last_num + 1).zfill(3)}"
                except:
                    self.id_nasabah = f"NAS{str(random.randint(11, 999)).zfill(3)}"
            else:
                self.id_nasabah = f"NAS{str(random.randint(11, 999)).zfill(3)}"
        
        if not self.nasabah_nama:
            self.nasabah_nama = self.pemilik or self.nama_properti or 'Nasabah'
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.nama_properti

# =====================================================
# MODEL 5: ArchiveMapping
# =====================================================
class ArchiveMapping(models.Model):
    kode_arsip = models.CharField(max_length=50, unique=True)
    dokumen = models.CharField(max_length=200)
    id_nasabah = models.CharField(max_length=50)
    nama_nasabah = models.CharField(max_length=100)
    rak = models.CharField(max_length=20)
    box = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'archive_mapping'  # ← PASTIKAN NAMA TABELNYA 'archive_mapping' (lowercase)
        managed = True  # ← Biarkan True agar Django bisa mengelola
    
    def __str__(self):
        return f"{self.kode_arsip} - {self.dokumen}"


# =====================================================
# MODEL 6: SurveyFoto
# =====================================================
class SurveyFoto(models.Model):
    nama_nasabah = models.CharField(max_length=100)
    lokasi_survey = models.CharField(max_length=200)
    tanggal_survey = models.DateField()
    petugas = models.CharField(max_length=100)
    foto_path = models.CharField(max_length=500, blank=True, null=True)
    foto_base64 = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # HAPUS updated_at - biarkan hanya created_at
    # updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'survey_foto'
        verbose_name_plural = 'Survey Foto'
        ordering = ['-tanggal_survey']
    
    def __str__(self):
        return f"{self.nama_nasabah} - {self.tanggal_survey}"

# =====================================================
# MODEL 7: NasabahMissing
# =====================================================
class NasabahMissing(models.Model):
    id_nasabah = models.CharField(max_length=20, unique=True, primary_key=True)
    nama = models.CharField(max_length=200)
    dokumen_list = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'missing_document_nasabah'
    
    def __str__(self):
        return f"{self.id_nasabah} - {self.nama}"


# =====================================================
# MODEL 8: DokumenChecklist
# =====================================================
class DokumenChecklist(models.Model):
    STATUS_CHOICES = [
        ('lengkap', 'Lengkap ✓'),
        ('kurang', 'Kurang ✗'),
        ('verifikasi', 'Perlu Verifikasi ⚠'),
    ]
    
    BAYAR_CHOICES = [
        ('lunas', 'Lunas'),
        ('belum', 'Belum Bayar'),
    ]
    
    nasabah = models.ForeignKey(NasabahMissing, on_delete=models.CASCADE, related_name='status_dokumen')
    tahun = models.CharField(max_length=4, default='2026')
    bulan = models.CharField(max_length=2)
    dokumen = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='kurang')
    bayar = models.CharField(max_length=10, choices=BAYAR_CHOICES, default='belum')
    tgl_bayar = models.DateField(null=True, blank=True)
    jatuh_tempo = models.DateField()
    catatan = models.TextField(blank=True, default='')
    
    class Meta:
        db_table = 'missing_document_checklist'
        unique_together = ['nasabah', 'tahun', 'bulan', 'dokumen']
    
    def __str__(self):
        return f"{self.nasabah.nama} - {self.tahun}-{self.bulan} - {self.dokumen}"


# =====================================================
# SIGNAL: Hapus Missing Document saat Asset dihapus
# LETAKKAN DI PALING BAWAH (SETELAH SEMUA CLASS DIDEKLARASIKAN)
# =====================================================
@receiver(pre_delete, sender=DataAsset)
def delete_missing_document_on_asset_delete(sender, instance, **kwargs):
    """Otomatis hapus missing document saat asset dihapus"""
    try:
        if instance.id_nasabah:
            # Hapus checklist terlebih dahulu
            DokumenChecklist.objects.filter(nasabah_id=instance.id_nasabah).delete()
            # Hapus nasabah
            NasabahMissing.objects.filter(id_nasabah=instance.id_nasabah).delete()
    except Exception as e:
        print(f"Error: {e}")

# =====================================================
# MODEL 9: AssetRekomendasi (UNTUK SHOW KE NASABAH)
# =====================================================
class AssetRekomendasi(models.Model):
    """
    Model untuk menyimpan asset yang direkomendasikan admin ke nasabah
    """
    STATUS_CHOICES = [
        ('aktif', 'Aktif'),
        ('diproses', 'Sedang Diproses'),
        ('terjual', 'Terjual'),
    ]
    
    asset = models.ForeignKey(DataAsset, on_delete=models.CASCADE, related_name='rekomendasi')
    rekomendasi_oleh = models.CharField(max_length=100, default='Admin')
    tanggal_rekomendasi = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='aktif')
    prioritas = models.IntegerField(default=0)  # Semakin tinggi, semakin prioritas
    catatan = models.TextField(blank=True, null=True)
    
    class Meta:
        db_table = 'asset_rekomendasi'
        ordering = ['-prioritas', '-tanggal_rekomendasi']
    
    def __str__(self):
        return f"{self.asset.nama_properti} - {self.rekomendasi_oleh}"
    
from django.db import models

class Asset(models.Model):
    nama_properti = models.CharField(max_length=200)
    lokasi = models.TextField()
    harga_limit = models.BigIntegerField()

    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('publish', 'Publish'),
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='draft'
    )

    def __str__(self):
        return self.nama_properti