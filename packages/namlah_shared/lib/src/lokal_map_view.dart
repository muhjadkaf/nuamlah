import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

/// TileLayer OpenStreetMap yang seragam untuk semua app Namlah/LokalMart.
class NamlahOsmTileLayer extends TileLayer {
  NamlahOsmTileLayer({
    super.key,
    this.userAgentPackageName = 'app.lokalmart.namlah',
  }) : super(
          urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
          userAgentPackageName: userAgentPackageName,
          maxZoom: 19,
        );

  final String userAgentPackageName;
}

/// FlutterMap + OSM tile yang sudah di-set dengan default wajar.
/// Layer spesifik app (marker, polyline rute angkot, circle, ...) dilempar
/// lewat [children] dan digambar di atas tile.
class NamlahMapView extends StatelessWidget {
  const NamlahMapView({
    super.key,
    this.mapController,
    required this.initialCenter,
    this.initialZoom = 12,
    this.minZoom = 10,
    this.maxZoom = 18,
    this.userAgentPackageName = 'app.lokalmart.namlah',
    this.children = const [],
    this.onTap,
  });

  final MapController? mapController;
  final LatLng initialCenter;
  final double initialZoom;
  final double minZoom;
  final double maxZoom;
  final String userAgentPackageName;
  final List<Widget> children;
  final void Function(TapPosition, LatLng)? onTap;

  @override
  Widget build(BuildContext context) {
    return FlutterMap(
      mapController: mapController,
      options: MapOptions(
        initialCenter: initialCenter,
        initialZoom: initialZoom,
        minZoom: minZoom,
        maxZoom: maxZoom,
        onTap: onTap,
      ),
      children: [
        NamlahOsmTileLayer(userAgentPackageName: userAgentPackageName),
        ...children,
      ],
    );
  }
}
