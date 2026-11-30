part of '../namlah_api.dart';

/// Hasil eksekusi aksi khusus template (undang anggota / peran ID).
typedef TemplateActionResult = ({
  bool ok,
  String? error,
  String? actionCode,
  int? taskId,
  Map<String, dynamic>? result,
});

/// Satu baris audit perubahan data dari template.
typedef TemplateAuditRow = ({
  int id,
  String type,
  String waktu,
  String aktor,
  String koloni,
  int? taskId,
  Map<String, dynamic> payload,
});

/// Hasil pengajuan/keputusan akses data (`grant`/`reject`/`revoke`).
typedef AccessMutationResult = ({
  bool ok,
  String? error,
  ActivityAccess? access,
});

/// Hasil cek akses; [source] salah satu `task`/`grant`/`ratu`/`none`.
typedef AccessCheckResult = ({bool allowed, String source, String reason});

/// Permukaan `NamlahApi`: field state + kontrak abstrak agar mixin per-domain
/// bisa saling memanggil. Implementasi ada di mixin domain dan di kelas utama.
mixin NamlahApiContract on NamlahApiClientBase {
  final OfflineSync _offline = OfflineSync();
  StoreStatus _storeStatus = StoreStatus.fallback;
  StreamSubscription<List<ConnectivityResult>>? _connectivitySub;
  bool _wasOffline = false;
  CatalogPage? _catalogMem;

  /// Profil toko milik user (app UMKM); null untuk app lain.
  OwnStore? store;
  CityKoloni? activeCity;

  /// Hasil registrasi terakhir (untuk ditampilkan ke user sebelum auto-login).
  ({
    String semutId,
    String portalLogin,
    String pinChannel,
    String telegramLinkUrl,
  })?
  lastRegistered;

  StoreStatus get storeStatus;
  bool get isStoreOpen;
  OfflineSync get offline;
  List<QueuedOrder> get pendingOrders;
  int get pendingOrdersCount;
  Future<void> init();
  Future<void> onClearLocalSession();
  Future<bool> checkSession();
  Future<({List<DriverJob> jobs, DriverSummary summary})>
  fetchDriverJobsAndSummary();
  Future<String?> acceptJob(int taskId, {double? fare});
  Future<String?> completeJob(int taskId, {String? note});
  Future<String?> setAngkutanService({
    required String semutId,
    required String koloniCode,
    required String pin,
    required String routeCode,
    required bool active,
    double? latitude,
    double? longitude,
  });
  Future<OwnStore?> fetchStore({bool force = false, int? partnerId});
  Future<String?> updateStore({
    String? name,
    String? phone,
    String? street,
    String? openHours,
    String? storeDescription,
    String? imageBase64,
    int? partnerId,
  });

  /// Opsi partner toko/UMKM untuk dropdown manage.
  Future<
    List<({int partnerId, String name, String semutId, String koloniCode})>
  >
  fetchUmkmPartners({String? koloniCode, String? q});
  Future<({bool ok, String? error, int? partnerId, String? semutId})>
  createUmkmStore({
    required String businessName,
    required String phone,
    required String koloniCode,
    String street = '',
    String openHours = '',
    String storeDescription = '',
    String semutId = '',
    double latitude = 0,
    double longitude = 0,
  });
  Future<String?> updateStoreLocation(
    double latitude,
    double longitude, {
    int? partnerId,
  });
  Future<List<StoreProduct>> fetchProducts();
  Future<String?> toggleSell(int submissionId);
  Future<List<KurasiItem>> fetchKurasiQueue();
  Future<String?> approveKurasi(int submissionId);
  Future<String?> rejectKurasi(int submissionId, String reason);
  Future<String?> createProduct({
    required String name,
    required double price,
    required String uom,
    required String category,
    required bool sellOnLokalmart,
    String? imageBase64,
  });
  Future<List<CashierOrder>> fetchCashierOrders();
  Future<({List<CashierOrder> orders, CashierSummary summary})>
  fetchCashierOrdersWithSummary({int? buyerId});
  Future<CashierOrderDetail?> fetchCashierOrderDetail(int orderId);
  Future<CheckoutResult> createCashierOrder({
    required String deliveryCustomerName,
    required double amount,
    String? deliveryPhone,
    String? deliveryAddress,
    String? note,
    String paymentMethod = 'Tunai',
    List<CartItem> lines = const [],
    int? buyerId,
  });
  Future<QrisCreateResult> createQrisInvoice({
    required int amount,
    required String reference,
  });
  Future<QrisStatusResult> checkQrisStatus({
    required String invoiceId,
    required int amount,
    String date = '',
  });
  Future<List<Buyer>> fetchBuyers();
  Future<Buyer> createBuyer({
    required String name,
    String? phone,
    String? address,
  });
  Future<Buyer> updateBuyer(
    int id, {
    String? name,
    String? phone,
    String? address,
  });
  Future<void> deleteBuyer(int id);
  Future<List<KasirContact>> fetchCashierContacts({String query = ''});
  Future<KasirContact> createCashierContact({
    required String name,
    String? phone,
    String? address,
    double? latitude,
    double? longitude,
  });
  Future<KasirContact> updateCashierContact(
    int id, {
    String? name,
    String? phone,
    String? address,
    double? latitude,
    double? longitude,
  });
  // ignore: unused_element
  List<String> get _catalogScopeParams;
  String get shoppingLabel;
  // ignore: unused_element
  String get _catalogCacheKey;
  Future<List<CityKoloni>> loadBundledCities();
  // ignore: unused_element
  Future<void> _saveCitiesCache(List<CityKoloni> cities);
  // ignore: unused_element
  Future<List<CityKoloni>?> _loadCitiesCache();
  Future<List<CityKoloni>> fetchCityKolonis();
  Future<List<CityKoloni>> fetchAllKolonis();
  Future<void> selectCity(CityKoloni city);
  Future<String?> switchColony(String koloniCode);
  Future<CityKoloni?> loadSavedCity();
  // ignore: unused_element
  Future<void> _saveCity(CityKoloni city);
  Future<bool> isOnline();
  // ignore: unused_element
  String get _storeKoloniCode;
  Future<StoreStatus> fetchStoreStatus({bool force = false});
  Future<bool> get checkoutInOfflineMode;
  Future<QueuedOrder> enqueueOrder({
    required List<CartItem> items,
    required bool delivery,
    String? shipName,
    String? shipPhone,
    String? shipAddress,
    String note = '',
    String paymentMethod = 'Tunai',
    double? total,
  });
  Future<int> syncOfflineOrders();
  Future<CatalogPage?> loadCatalogCache();
  // ignore: unused_element
  Future<void> _saveCatalogCache(CatalogPage page);
  Future<String?> loginPin(String identifier, String pin);
  Future<String?> changePin({
    String? currentPassword,
    String? currentPin,
    required String pin,
  });
  Future<bool?> fetchPinStatus();
  Future<String?> deletePin({String? currentPassword, String? currentPin});
  Future<String?> setNamaSapaan(String value);
  Future<Uint8List?> fetchAvatarBytes();
  Future<String?> register({
    required String displayName,
    required String phone,
    required String koloniCode,
  });
  Future<String?> changePassword({
    required String currentPassword,
    required String newPassword,
  });
  Future<JastipComparePage> fetchJastipCompare({
    String? q,
    int limit = 60,
    int offset = 0,
  });
  Future<List<LokalMartPromo>> fetchPromos({int limit = 8});
  Future<CatalogSnapshot?> fetchCatalogSnapshot({int? since});
  Future<CatalogPage> fetchCatalogPage({
    int offset = 0,
    int limit = 24,
    String? category,
    String? categoryPath,
    bool forceRefresh = false,
    String? scope,
    String? query,
    String? kind,
  });
  Future<List<PartnerPin>> fetchPins(String koloniCode);
  Future<List<ForumPost>> fetchPosts({
    String? koloniCode,
    int? forumId,
    int? parentId,
  });
  Future<List<ForumSpace>> fetchForumSpaces();
  Future<({bool ok, String? error})> createPost({
    required String body,
    String? title,
    required String koloniCode,
    required String semutId,
    int? forumId,
    int? parentId,
  });
  Future<List<BlogPostSummary>> fetchArticles();
  Future<BlogPostDetail?> fetchArticle(int id);
  Future<List<SocialContact>> fetchContacts(String koloniCode);
  Future<List<ChatMessage>> fetchMessages({
    required String koloniCode,
    required int partnerId,
  });
  Future<({bool ok, String? error, int? id})> sendMessage({
    required String koloniCode,
    required int partnerId,
    required String body,
  });
  Future<({bool ok, String? error, int? id})> createTask({
    required String title,
    String? koloniCode,
    int? projectId,
    int? assigneePartnerId,
    String? stageCode,
    String? dueDate,
    String? description,
    String kind = 'umum',
  });

  /// Opsi tahap (project.task.type) untuk dropdown form aktivitas.
  Future<List<({int id, String stageCode, String name})>> fetchTaskStages({
    String? koloniCode,
    int? projectId,
  });
  Future<String?> updateTask(
    int taskId, {
    String? title,
    int? assigneePartnerId,
    String? stageCode,
    String? dueDate,
    String? description,
    String? priority,
    bool? active,
  });
  Future<String?> deleteTask(int taskId);
  Future<List<KanbanPhase>> fetchKanban(String koloniCode);
  Future<List<ElearningEvent>> fetchElearningMilestones(String koloniCode);

  /// Katalog template program kerja milik platform (read-only untuk koperasi).
  Future<List<WorkTemplate>> fetchWorkTemplates({String? kind});

  /// Pakai template; server yang menentukan hasil Aktivitas atau Misi.
  Future<
    ({
      bool ok,
      String? error,
      List<({int id, String kind, String roleCode, String planCode})> tasks,
    })
  >
  applyWorkTemplate({
    required int templateId,
    String? koloniCode,
    int? assigneePartnerId,
    List<String>? roleCodes,
  });

  /// Misi berbasis role, cache terpisah dari Aktivitas.
  Future<List<MissionTask>> fetchMissions({
    String? roleCode,
    String? koloniCode,
    int limit = 100,
    bool forceRefresh = false,
  });
  Future<MissionTask?> fetchMissionDetail(int missionId);

  /// Jalankan aksi template (invite_member / set_role) dengan misi + audit.
  Future<TemplateActionResult> executeTemplateAction({
    required int templateId,
    required String actionCode,
    String? koloniCode,
    String? email,
    String? name,
    String? roleCode,
    String? targetRoleCode,
    String? membershipId,
    String? partnerId,
    String? mode,
    String? reason,
    int? taskId,
  });

  /// Jejak penambahan/perubahan/pengurangan data dari template terpilih.
  Future<List<TemplateAuditRow>> fetchTemplateAudit(int templateId);

  /// Daftar pengajuan akses data/record yang masih terkait aktivitas/template.
  Future<List<ActivityAccess>> fetchAccesses({
    String? templateCode,
    int? taskId,
    String? state,
    int limit = 100,
  });

  /// Ajukan akses ke satu record untuk keperluan pelaksanaan tugas.
  Future<AccessMutationResult> requestAccess({
    required String templateCode,
    int? taskId,
    required String model,
    required int resId,
    required String operation,
    required String reason,
  });

  /// Setujui/tolak/cabut pengajuan akses berdasarkan [decision].
  Future<AccessMutationResult> decideAccess(
    int id,
    String decision, {
    String? reason,
    String? note,
    String? expiresAt,
  });

  /// Cek apakah pemakai saat ini diizinkan mengoperasikan record tertentu.
  Future<AccessCheckResult> checkAccess({
    required String model,
    required int resId,
    required String operation,
    String? templateCode,
  });
  Future<Map<String, dynamic>> checkoutGuest({
    required List<Map<String, dynamic>> items,
    required String fulfillment,
    required String shipName,
    required String shipPhone,
    required String shipAddress,
    String? note,
    required String clientRef,
    String? guestName,
    String? guestPhone,
    String? guestAddress,
    String paymentMethod = 'cod',
  });
  Future<IdentityCardInfo> fetchIdentityCard();
  Future<IdentityCardInfo> scanIdentityCard(String code);
  Future<WalletInfo> fetchWallet();
  Future<List<WalletHistoryItem>> fetchWalletHistory({int limit = 50});
  Future<({bool ok, String? error, TopupRequest? topup})> requestTopup({
    required double amount,
    String? note,
  });
  Future<List<TopupRequest>> fetchTopups({String scope = 'mine'});
  Future<({bool ok, String? error})> approveTopup(int id);
  Future<({bool ok, String? error})> rejectTopup(int id, {String? reason});
  Future<Profile?> fetchProfile();
  Future<({bool ok, String? error})> updateProfile({
    String? displayName,
    String? namaSapaan,
    String? phone,
    String? image,
  });
  Future<UnreadCounts> fetchUnread({
    String? chatSince,
    String? forumSince,
    String? articleSince,
  });
  Future<Map<String, String>> lastReadTimes();
  Future<void> markAllRead();
  Future<BerandaNotifications> fetchBerandaNotifications({
    String? since,
    String? chat,
    String? forum,
    String? article,
  });
  Future<({bool ok, String? error, String? portalLogin, String? semutId})>
  registerSemut({
    required String displayName,
    required String phone,
    String password = '',
    String? pin,
    String koloniCode = 'koloni_kaliwates',
  });
  Future<List<({String code, String name})>> fetchJoinableKolonis();
  Future<({bool ok, String? error})> applyRole({
    required String semutId,
    required String roleCode,
    required String koloniCode,
  });
  Future<
    ({List<Map<String, dynamic>> tasks, List<Map<String, dynamic>> memory})
  >
  fetchMyRoleRequests();
  Future<
    ({List<Map<String, dynamic>> tasks, List<Map<String, dynamic>> memory})
  >
  fetchRoleQueue();
  Future<({bool ok, String? error})> decideRoleRequest(
    String requestId,
    String action,
  );
  Future<({bool ok, String? error})> decideRoleTask(
    int taskId,
    String action, {
    String? reason,
  });
  Future<({bool ok, String? error})> switchRole(String roleCode);
  Future<ColonyPage> fetchColonies({
    String query = '',
    int offset = 0,
    int limit = 50,
  });
  Future<KoloniDetail> fetchKoloniMembers(String koloniCode);

  /// Opsi anggota koloni untuk dropdown (partnerId = nilai referensi tugas).
  Future<List<({int partnerId, String name, String semutId, String role})>>
  fetchKoloniMemberOptions({String? koloniCode, String? q});

  /// Role resmi dari backend (menghindari beda daftar di client).
  Future<List<({String code, String label, bool privileged})>>
  fetchKoloniRoles();
  Future<({bool ok, String? error, int? partnerId})> inviteKoloniMember({
    required String koloniCode,
    required String email,
    required String name,
    required String roleCode,
  });
  Future<({bool ok, String? error})> setKoloniMemberRole(
    int membershipId, {
    required String roleCode,
    String? koloniCode,
  });
  Future<({bool ok, String? error})> removeKoloniMember(
    int membershipId, {
    String? koloniCode,
  });
  Future<
    ({bool ok, String? error, bool pending, Map<String, dynamic>? request})
  >
  joinKoloni(String koloniCode);
  Future<
    ({
      int semutTerdaftar,
      int menungguValidasi,
      int orderHariIni,
      double orderNilaiHariIni,
      int tugasSaya,
      int koloniTerdaftar,
    })
  >
  fetchAdminStats();
  Future<
    ({int value, String? valueSub, List<({String label, String value})> rows})
  >
  fetchKpiDetail({required String kind});
  Future<List<Map<String, dynamic>>> fetchWhatsappLogs({
    int limit = 50,
    String? koloniCode,
  });
  Future<String?> retryWhatsappLog(int id, {String? note});
  Future<String?> updateWhatsappLog(int id, {String? status, String? note});
  Future<String?> deleteWhatsappLog(int id);
  Future<({bool ok, String? error, int? id})> sendWhatsappMessage({
    required String phone,
    required String message,
    String? koloniCode,
  });
  Future<IotSitePage> fetchIotSites({
    String q = '',
    int limit = 50,
    int offset = 0,
  });
  Future<IotCameraPage> fetchIotCameras(int siteId, {int limit = 100});
  String iotSnapshotUrl(int cameraId);
  Future<({bool ok, String? error, int? id})> createIotSite({
    required String name,
    String? koloniCode,
    String? address,
    String? note,
    int sequence = 10,
    bool active = true,
  });
  Future<String?> updateIotSite(
    int id, {
    String? name,
    String? koloniCode,
    String? address,
    String? note,
    int? sequence,
    bool? active,
  });
  Future<String?> deleteIotSite(int id);
  Future<String?> createIotCamera({
    required int siteId,
    required String name,
    required String streamUrl,
    String streamType = 'hls',
    String status = 'offline',
    int sequence = 10,
    String? note,
    String? username,
    String? password,
    String? snapshotBase64,
  });
  Future<String?> updateIotCamera(
    int id, {
    String? name,
    String? streamUrl,
    String? streamType,
    String? status,
    int? sequence,
    String? note,
    String? username,
    String? password,
    String? snapshotBase64,
  });
  Future<String?> deleteIotCamera(int id);
  Future<String?> setIotCameraStatus(int id, String status);
  Future<String?> iotCameraHeartbeat(int id, {String? snapshotBase64});
  Future<String?> uploadIotCameraSnapshot(int id, String imageBase64);
  Future<List<PustakaCategory>> fetchPustakaCategories({
    bool includeInactive = false,
  });
  Future<PustakaBookPage> fetchPustakaBooks({
    String q = '',
    int? categoryId,
    int limit = 24,
    int offset = 0,
    bool includeUnpublished = false,
  });
  Future<PustakaBook?> fetchPustakaBook(int bookId);
  Future<String?> savePustakaProgress(
    int bookId, {
    required double percent,
    int page = 0,
  });
  String pustakaFileUrl(int bookId, {String format = 'pdf'});
  String pustakaCoverUrl(int bookId);
  Future<({bool ok, String? error, int? id})> createPustakaCategory({
    required String name,
    int sequence = 10,
    bool active = true,
  });
  Future<String?> updatePustakaCategory(
    int id, {
    String? name,
    int? sequence,
    bool? active,
  });
  Future<String?> deletePustakaCategory(int id);
  Future<String?> createPustakaBook({
    required String title,
    String? author,
    String? publisher,
    int? year,
    String? isbn,
    String language = 'id',
    int? categoryId,
    String? koloniCode,
    String access = 'member',
    String? description,
    int pageCount = 0,
    String? coverBase64,
    String? pdfBase64,
    String? pdfFileName,
    String? epubBase64,
    String? epubFileName,
    bool published = false,
  });
  Future<String?> updatePustakaBook(
    int id, {
    String? title,
    String? author,
    String? publisher,
    int? year,
    String? isbn,
    String? language,
    int? categoryId,
    String? koloniCode,
    String? access,
    String? description,
    int? pageCount,
    String? coverBase64,
    String? pdfBase64,
    String? pdfFileName,
    String? epubBase64,
    String? epubFileName,
    bool? published,
  });
  Future<String?> deletePustakaBook(int id);
  Future<String?> publishPustakaBook(int id, {required bool published});
  Future<List<Map<String, dynamic>>> fetchColonyJoinRequests({
    String scope = 'mine',
  });
  Future<({bool ok, String? error})> decideColonyJoinRequest(
    int taskId,
    String action, {
    String? reason,
  });
  Future<List<ProductSubmission>> fetchMySubmissions();
  Future<({bool found, String name, int productId, double price})>
  lookupProduct(String barcode);
  Future<({bool ok, String? error, int? id})> submitProductSurvey({
    required String name,
    required double price,
    required int storePartnerId,
    String barcode = '',
    String sku = '',
    String category = '',
    String uom = 'Unit',
    String notes = '',
    String? image,
    String kind = 'survey',
  });
  Future<({bool ok, String? error, int? id})> submitJastip({
    required String name,
    required double price,
    String category = '',
    String notes = '',
    String store = 'MR DIY',
    String barcode = '',
    String? image,
  });
  Future<({bool ok, String? error, int? id})> submitUsedGoods({
    required String name,
    required double price,
    String tawaran = 'jual',
    double deposit = 0,
    String? dueDate,
    String condition = 'Baik',
    String category = '',
    String notes = '',
    String? image,
  });
  Future<List<ProductSubmission>> fetchSubmissionQueue({
    String status = 'pending',
  });
  Future<({bool ok, String? error})> patchSubmission(
    int id,
    String action, {
    String? reason,
    Map<String, dynamic>? edits,
  });
  Future<({List<KoloniNetworkNode> network, List<KoloniLinkRow> links})>
  fetchNetwork();
  Future<({bool ok, String? error})> proposeLink({
    required String toKoloniCode,
    String message = '',
  });
  Future<({bool ok, String? error})> reviewKoloniLink(
    int linkId,
    String action, {
    String? message,
  });
  Future<List<MegaCandidate>> fetchMegaCandidates();
  Future<({bool ok, String? error})> toggleMegaPick(
    int submissionId,
    bool active,
  );
  /// ADR-002 D5: pengajuan koloni selalu `pending` + validasi admin Namlah.
  Future<
    ({
      bool ok,
      String? error,
      String? portalLogin,
      String? semutId,
      String? koloniCode,
      String? status,
      bool approvalRequired,
      int? membershipId,
      int? departmentId,
      String? message,
    })
  >
  createKoloni({
    required String founderName,
    required String founderPhone,
    required String koloniName,
    required String kecamatan,
    required String password,
    String? founderEmail,
  });
  Future<List<CategoryNode>> fetchCategoryTree({String? query, String? scope});
  Future<CatalogPage> fetchJastipPage({
    int offset = 0,
    int limit = 24,
    String? q,
    String? categoryPath,
  });
  Future<List<CatalogProduct>> fetchCatalog({
    String? query,
    bool forceRefresh = false,
  });
  Future<List<MapPoint>> fetchMapPoints({String? koloni});
  Future<List<CustomerOrder>> fetchMyOrders();
  Future<CustomerSummary> fetchMySummary();
  Future<List<Map<String, dynamic>>> fetchSocialContacts();
  Future<List<Map<String, dynamic>>> fetchSocialMessages(int withPartnerId);
  Future<bool> sendSocialMessage(int withPartnerId, String body);
  Future<CompareResult> fetchCompare(int odooId);
  Future<({int id, String name})?> checkout({
    required List<CartItem> items,
    required bool delivery,
    String? shipName,
    String? shipPhone,
    String? shipAddress,
    String note = '',
    String paymentMethod = 'Tunai',
  });
  Future<List<DiscussChannel>> fetchDiscussChannels();
  Future<({List<DiscussMessage> messages, bool hasMore})> fetchDiscussMessages({
    required int channelId,
    int? before,
    int limit = 40,
  });
  Future<void> postDiscussMessage({
    required int channelId,
    required String body,
    int? parentId,
  });
  Future<void> markDiscussChannelSeen(int channelId);
  Future<({String url, String token, String room, String identity})>
  fetchLivekitToken({int? channelId, int? taskId, String? room});
  Future<({String inviteUrl, String room, String? expiresAt})>
  fetchGuestCallLink({int? channelId, int? partnerId, String? room});
  // ignore: unused_element
  String _cartKeyFor(int? customerId);
  Future<List<CartItem>> loadCart();
  Future<List<CartItem>> loadCartFor(int? customerId);
  Future<void> saveCart(List<CartItem> items);
  Future<void> saveCartFor(List<CartItem> items, int? customerId);
  Future<TransportProfile?> fetchTransportProfile();
  Future<String?> saveTransportProfile({
    String? vehicleType,
    String? vehiclePlate,
    String? vehicleColor,
    String? phone,
  });
  Future<String?> toggleTransportGps({
    required bool active,
    double? latitude,
    double? longitude,
  });
  Future<List<OjekPlace>> searchOjekPlace(String query);
  Future<OjekRoute> computeOjekRoute(LatLng origin, LatLng destination);
  Future<BookTripResult> bookTrip({
    required String pickup,
    required String dropoff,
    required double fare,
    String notes = '',
    int driverPartnerId = 0,
    double? originLat,
    double? originLng,
    double? destLat,
    double? destLng,
    int distanceMeters = 0,
    int durationSeconds = 0,
    String paymentMethod = 'cod',
    List<List<double>> routePoints = const [],
    String jobKind = 'ojek',
  });
  Future<List<TripHistory>> fetchTripHistory();
  Future<({String? url, String? error, int? expiresAt})> shareTrip(
    int taskId, {
    int ttlSeconds = 604800,
  });
  Future<TripReceipt> fetchTripReceipt(int taskId, {String token = ''});
  Future<TripHistory?> resolveTripShare({
    required int taskId,
    String token = '',
  });
  Future<TaskMapSnapshot> fetchTaskMap({
    String? kind,
    String? template,
    String? stage,
    int? taskId,
    bool activeOnly = false,
  });
  Future<String?> rateTrip({
    required int taskId,
    required int score,
    required String role,
  });
  Future<List<OnlineDriver>> fetchOnlineTransport({String role = 'ojek'});
  Future<List<ChatterMessage>> fetchChatterMessages({
    required String model,
    required int resId,
  });
  Future<({bool ok, String? error, int? id})> postChatterMessage({
    required String model,
    required int resId,
    required String body,
  });
  Future<({bool ok, String? error, int moved, int failedCount})> moveProducts({
    required List<int> submissionIds,
    String? koloniCode,
    String? categoryPath,
    String? kind,
  });
  Future<void> clearCart();
  Future<({bool enabled, String login, bool setupPending})>
  fetchAuthenticatorStatus();
  Future<({bool ok, String? error})> activateAuthenticator();
  Future<
    ({bool ok, String? error, String code, int period, int secondsRemaining})
  >
  fetchAuthenticatorCode();
  Future<
    ({
      bool ok,
      String? error,
      String secret,
      String otpauthUrl,
      String qrPngBase64,
    })
  >
  setupAuthenticator();
  Future<({bool ok, String? error})> enableAuthenticator(String code);
  Future<({bool ok, String? error})> disableAuthenticator(String code);
  Future<({List<Map<String, dynamic>> items, int total})> fetchQrCodes({
    String? q,
    int? categoryId,
    String? kind,
    String? status,
    int limit = 500,
    int offset = 0,
  });
  Future<Map<String, dynamic>> createQrCode(Map<String, dynamic> body);
  Future<Map<String, dynamic>> updateQrCode(int id, Map<String, dynamic> body);
  Future<bool> deleteQrCode(int id);
  Future<List<Map<String, dynamic>>> fetchQrCategories();
  Future<Map<String, dynamic>> createQrCategory(Map<String, dynamic> body);
  Future<Map<String, dynamic>> updateQrCategory(
    int id,
    Map<String, dynamic> body,
  );
  Future<bool> deleteQrCategory(int id);
  Future<Map<String, dynamic>> resolveQrCode(String raw);
  Future<Map<String, dynamic>> fetchQrTransactions(int id, {int limit = 5});
  Future<Map<String, dynamic>> revokeQrCode(int id);
  Future<Map<String, dynamic>> lookupIdentityQr(String semutId);
  Future<Map<String, dynamic>> exportQrRegistry(String format);
  Future<Map<String, dynamic>> fetchTraceSummary();
  Future<List<Map<String, dynamic>>> fetchTraceBatches({
    String? q,
    String? status,
    int? factoryId,
    int? productId,
  });
  Future<Map<String, dynamic>> createTraceBatch(Map<String, dynamic> body);
  Future<Map<String, dynamic>> fetchTraceBatch(int id);
  Future<Map<String, dynamic>> updateTraceBatch(
    int id,
    Map<String, dynamic> body,
  );
  Future<Map<String, dynamic>> generateTraceSerials(int batchId, int qty);
  Future<Map<String, dynamic>> createTraceCarton(List<int> unitIds);
  Future<Map<String, dynamic>> fetchTraceCarton(int id);
  Future<Map<String, dynamic>> traceLookup(String code);
  Future<Map<String, dynamic>> traceTransfer({
    required String code,
    required String toKind,
    int? toPartnerId,
    int? toCompanyId,
    String? location,
    String? note,
    String? status,
  });
  Future<({List<Map<String, dynamic>> items, int total})> fetchTraceUnits({
    String? q,
    String? status,
    int? batchId,
    int? factoryId,
    int? productId,
    String? ownerKind,
    String? expiry,
    int limit = 100,
    int offset = 0,
  });
  Future<Map<String, dynamic>> fetchTraceUnit(String serial);
  Future<Map<String, dynamic>> updateTraceUnit(
    String serial,
    Map<String, dynamic> body,
  );
  Future<int> traceBulkEdit({
    required Map<String, dynamic> filters,
    required Map<String, dynamic> set,
  });
  Future<List<Map<String, dynamic>>> tracePartners(String q);
  Future<Map<String, dynamic>> seedTraceDemo({
    String factoryCode = 'KALI',
    int qty = 24,
  });

  /// Wrapper untuk notify dari mixin yang tidak bisa memanggil
  /// `notifyListeners()` langsung.
  void _notifyChanged();
}
