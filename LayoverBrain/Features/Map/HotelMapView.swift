import SwiftUI
import MapKit

struct HotelMapView: View {
    let airport: Airport
    let hotels: [Hotel]
    @State private var position: MapCameraPosition

    init(airport: Airport, hotels: [Hotel]) {
        self.airport = airport
        self.hotels = hotels
        self._position = State(initialValue: .region(MKCoordinateRegion(
            center: airport.coordinate,
            latitudinalMeters: 16000,
            longitudinalMeters: 16000
        )))
    }

    var body: some View {
        Map(position: $position) {
            Marker(airport.code, systemImage: "airplane", coordinate: airport.coordinate)
                .tint(.blue)
            ForEach(hotels) { hotel in
                Marker(hotel.name, systemImage: "bed.double.fill", coordinate: hotel.coordinate)
                    .tint(Color.accentColor)
            }
        }
        .navigationTitle("hotels near \(airport.code)")
        .navigationBarTitleDisplayMode(.inline)
    }
}
