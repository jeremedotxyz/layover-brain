import SwiftUI
import MapKit

struct HotelDetailView: View {
    let hotel: Hotel
    let airport: Airport
    @State private var placesService = PlacesService()
    @State private var mapPosition: MapCameraPosition

    init(hotel: Hotel, airport: Airport) {
        self.hotel = hotel
        self.airport = airport
        self._mapPosition = State(initialValue: .region(MKCoordinateRegion(
            center: hotel.coordinate,
            latitudinalMeters: 8000,
            longitudinalMeters: 8000
        )))
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                // MARK: - Hotel info
                VStack(alignment: .leading, spacing: 6) {
                    Text(hotel.name)
                        .font(.title2)
                        .fontWeight(.semibold)
                    if let address = hotel.address {
                        Text(address)
                            .font(.subheadline)
                            .foregroundStyle(.secondary)
                    }
                    Text("\(hotel.formattedDistance) from \(airport.code)")
                        .font(.subheadline)
                        .fontWeight(.semibold)
                        .foregroundStyle(Color.accentColor)

                    HStack(spacing: 12) {
                        if let phoneURL = hotel.phoneURL, let phoneNumber = hotel.phoneNumber {
                            Link(destination: phoneURL) {
                                Label(phoneNumber, systemImage: "phone.fill")
                            }
                            .buttonStyle(.bordered)
                        }
                        if let websiteURL = hotel.websiteURL {
                            Link(destination: websiteURL) {
                                Label("website", systemImage: "safari.fill")
                            }
                            .buttonStyle(.bordered)
                        }
                    }
                    .font(.subheadline)
                    .padding(.top, 4)
                }
                .padding(.horizontal)

                // MARK: - Map
                Map(position: $mapPosition) {
                    Marker(airport.code, systemImage: "airplane", coordinate: airport.coordinate)
                        .tint(.blue)
                    Marker(hotel.name, systemImage: "bed.double.fill", coordinate: hotel.coordinate)
                        .tint(Color.accentColor)
                }
                .frame(height: 180)
                .clipShape(RoundedRectangle(cornerRadius: 12))
                .padding(.horizontal)

                // MARK: - Nearby highlights
                VStack(alignment: .leading, spacing: 16) {
                    Text("nearby highlights")
                        .font(.headline)
                        .padding(.horizontal)

                    switch placesService.state {
                    case .idle, .loading:
                        HStack(spacing: 8) {
                            ProgressView()
                            Text("finding what's around here...")
                                .font(.subheadline)
                                .foregroundStyle(.secondary)
                        }
                        .padding(.horizontal)

                    case .empty:
                        Text("nothing notable came back nearby. the hotel might just be in a quiet patch.")
                            .font(.subheadline)
                            .foregroundStyle(.secondary)
                            .padding(.horizontal)

                    case .failed:
                        Text("couldn't load nearby places right now.")
                            .font(.subheadline)
                            .foregroundStyle(.secondary)
                            .padding(.horizontal)

                    case .loaded:
                        ForEach(PlaceCategory.allCases) { category in
                            let places = placesService.highlights.places(for: category)
                            if !places.isEmpty {
                                VStack(alignment: .leading, spacing: 8) {
                                    Label(category.title, systemImage: category.systemImage)
                                        .font(.subheadline)
                                        .fontWeight(.semibold)
                                        .foregroundStyle(Color.accentColor)
                                        .padding(.horizontal)
                                    ForEach(places) { place in
                                        VStack(alignment: .leading, spacing: 2) {
                                            HStack(alignment: .firstTextBaseline) {
                                                Text(place.name)
                                                    .font(.subheadline)
                                                    .fontWeight(.medium)
                                                Spacer()
                                                Text(place.formattedDistance)
                                                    .font(.caption)
                                                    .foregroundStyle(.secondary)
                                            }
                                            if let address = place.address {
                                                Text(address)
                                                    .font(.caption)
                                                    .foregroundStyle(.secondary)
                                                    .lineLimit(1)
                                            }
                                        }
                                        .padding(.horizontal)
                                    }
                                }
                            }
                        }
                    }
                }
            }
            .padding(.vertical)
        }
        .navigationTitle(hotel.name)
        .navigationBarTitleDisplayMode(.inline)
        .task {
            await placesService.search(around: hotel)
        }
    }
}
