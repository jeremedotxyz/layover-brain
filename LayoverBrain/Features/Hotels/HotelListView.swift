import SwiftUI

struct HotelListView: View {
    let airport: Airport
    @State private var service = HotelSearchService()

    var body: some View {
        Group {
            switch service.state {
            case .idle, .loading:
                VStack(spacing: 12) {
                    ProgressView()
                    Text("looking for hotels near \(airport.code)...")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)

            case .loaded:
                List(service.hotels) { hotel in
                    NavigationLink {
                        HotelDetailView(hotel: hotel, airport: airport)
                    } label: {
                        HotelRow(hotel: hotel, airport: airport)
                    }
                }
                .listStyle(.plain)

            case .empty:
                ContentUnavailableView(
                    "no hotels within 5 miles",
                    systemImage: "bed.double",
                    description: Text("nothing came back for \(airport.code). try another airport — some of them are just far from everything.")
                )

            case .failed(let message):
                ContentUnavailableView(
                    "couldn't search right now",
                    systemImage: "wifi.exclamationmark",
                    description: Text(message)
                )
            }
        }
        .toolbar {
            if case .loaded = service.state, !service.hotels.isEmpty {
                ToolbarItem(placement: .topBarTrailing) {
                    NavigationLink {
                        HotelMapView(airport: airport, hotels: service.hotels)
                    } label: {
                        Label("Map", systemImage: "map")
                    }
                }
            }
        }
        .task(id: airport.code) {
            await service.search(around: airport)
        }
    }
}

private struct HotelRow: View {
    let hotel: Hotel
    let airport: Airport

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack(alignment: .firstTextBaseline) {
                Text(hotel.name)
                    .font(.headline)
                Spacer()
                Text(hotel.formattedDistance)
                    .font(.subheadline)
                    .fontWeight(.semibold)
                    .foregroundStyle(Color.accentColor)
            }
            if let address = hotel.address {
                Text(address)
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
                    .lineLimit(1)
            }
            HStack(spacing: 16) {
                if let phoneURL = hotel.phoneURL, let phoneNumber = hotel.phoneNumber {
                    Link(phoneNumber, destination: phoneURL)
                        .font(.subheadline)
                }
                if let websiteURL = hotel.websiteURL {
                    Link("website", destination: websiteURL)
                        .font(.subheadline)
                }
            }
        }
        .padding(.vertical, 4)
    }
}
