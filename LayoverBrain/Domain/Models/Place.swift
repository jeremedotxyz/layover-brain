import Foundation
import CoreLocation
import MapKit

/// A nearby highlight around a hotel — somewhere worth going, not somewhere
/// to sleep. Same rule as Hotel: no ratings, no review counts. MapKit
/// doesn't provide them, so they don't exist here.
struct Place: Identifiable, Hashable {
    let id = UUID()
    let name: String
    let category: PlaceCategory
    let address: String?
    let latitude: Double
    let longitude: Double
    /// Straight-line distance from the hotel, in miles.
    let distanceMiles: Double

    var coordinate: CLLocationCoordinate2D {
        CLLocationCoordinate2D(latitude: latitude, longitude: longitude)
    }

    var formattedDistance: String {
        String(format: "%.1f mi", distanceMiles)
    }

    init(mapItem: MKMapItem, category: PlaceCategory, hotel: Hotel) {
        self.name = mapItem.name ?? "Unnamed place"
        self.category = category
        self.address = mapItem.placemark.title
        self.latitude = mapItem.placemark.coordinate.latitude
        self.longitude = mapItem.placemark.coordinate.longitude

        let placeLocation = CLLocation(latitude: latitude, longitude: longitude)
        let hotelLocation = CLLocation(latitude: hotel.latitude, longitude: hotel.longitude)
        self.distanceMiles = placeLocation.distance(from: hotelLocation) / 1609.34
    }
}

enum PlaceCategory: String, CaseIterable, Identifiable {
    case attractions
    case foodDrink
    case parks

    var id: String { rawValue }

    var title: String {
        switch self {
        case .attractions: return "things to see"
        case .foodDrink: return "food & drink"
        case .parks: return "parks & viewpoints"
        }
    }

    var systemImage: String {
        switch self {
        case .attractions: return "star.fill"
        case .foodDrink: return "fork.knife"
        case .parks: return "tree.fill"
        }
    }

    /// The natural-language query MapKit gets for this category.
    var searchQuery: String {
        switch self {
        case .attractions: return "tourist attractions"
        case .foodDrink: return "restaurants"
        case .parks: return "parks"
        }
    }
}

/// The three grouped lists a hotel detail view shows.
struct NearbyHighlights {
    var attractions: [Place] = []
    var foodDrink: [Place] = []
    var parks: [Place] = []

    var isEmpty: Bool {
        attractions.isEmpty && foodDrink.isEmpty && parks.isEmpty
    }

    func places(for category: PlaceCategory) -> [Place] {
        switch category {
        case .attractions: return attractions
        case .foodDrink: return foodDrink
        case .parks: return parks
        }
    }
}
