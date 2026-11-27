/// Model E-Wallet pribadi (modul loyalty Odoo, program_type=ewallet).
class WalletInfo {
  final int cardId;
  final String programName;
  final String code;
  final double balance;
  final String balanceDisplay;
  final String currency;
  final String pointName;
  final bool canApprove;

  const WalletInfo({
    required this.cardId,
    required this.programName,
    required this.code,
    required this.balance,
    required this.balanceDisplay,
    required this.currency,
    required this.pointName,
    required this.canApprove,
  });

  factory WalletInfo.fromJson(Map<String, dynamic> json) => WalletInfo(
        cardId: (json['cardId'] as num?)?.toInt() ?? 0,
        programName: '${json['programName'] ?? 'E-Wallet'}',
        code: '${json['code'] ?? ''}',
        balance: (json['balance'] as num?)?.toDouble() ?? 0,
        balanceDisplay: '${json['balanceDisplay'] ?? ''}',
        currency: '${json['currency'] ?? 'IDR'}',
        pointName: '${json['pointName'] ?? 'Rp'}',
        canApprove: json['canApprove'] == true,
      );
}

class WalletHistoryItem {
  final int id;
  final String description;
  final double amount;
  final String type; // topup | usage
  final String date;

  const WalletHistoryItem({
    required this.id,
    required this.description,
    required this.amount,
    required this.type,
    required this.date,
  });

  factory WalletHistoryItem.fromJson(Map<String, dynamic> json) => WalletHistoryItem(
        id: (json['id'] as num?)?.toInt() ?? 0,
        description: '${json['description'] ?? ''}',
        amount: (json['amount'] as num?)?.toDouble() ?? 0,
        type: '${json['type'] ?? 'usage'}',
        date: '${json['date'] ?? ''}',
      );
}

class TopupRequest {
  final int id;
  final int partnerId;
  final String partnerName;
  final String koloniCode;
  final double amount;
  final String note;
  final String state; // pending | approved | rejected
  final String rejectReason;
  final String processedBy;
  final String processedAt;
  final String createdAt;

  const TopupRequest({
    required this.id,
    required this.partnerId,
    required this.partnerName,
    required this.koloniCode,
    required this.amount,
    required this.note,
    required this.state,
    required this.rejectReason,
    required this.processedBy,
    required this.processedAt,
    required this.createdAt,
  });

  factory TopupRequest.fromJson(Map<String, dynamic> json) => TopupRequest(
        id: (json['id'] as num?)?.toInt() ?? 0,
        partnerId: (json['partnerId'] as num?)?.toInt() ?? 0,
        partnerName: '${json['partnerName'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        amount: (json['amount'] as num?)?.toDouble() ?? 0,
        note: '${json['note'] ?? ''}',
        state: '${json['state'] ?? 'pending'}',
        rejectReason: '${json['rejectReason'] ?? ''}',
        processedBy: '${json['processedBy'] ?? ''}',
        processedAt: '${json['processedAt'] ?? ''}',
        createdAt: '${json['createdAt'] ?? ''}',
      );
}
